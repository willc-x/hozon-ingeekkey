#!/usr/bin/env python3
"""从 iPhone 的加密本地备份中提取哪吒汽车蓝牙钥匙数据，生成 .ingeekkey 备份。

本工具只读取你指定的本地备份目录；不会连接网络，也不会修改备份。
输出的 .ingeekkey 含有可用于连接车辆的密钥材料，请按密码同等对待。
"""
from __future__ import annotations

import argparse
import base64
import datetime as _dt
import getpass
import hashlib
import hmac
import json
import os
import plistlib
import re
import sqlite3
import struct
import sys
import tempfile
from pathlib import Path
from typing import Any

FORMAT = "com.hozon.ingeekkey.backup"
VERSION = 1
MAX_TA_BYTES = 128 * 1024
MAX_KEYCHAIN_BYTES = 4096
MAX_BACKUP_BYTES = 512 * 1024
APP_DOMAIN = "AppDomain-com.hozon.sales.app"


class ExtractError(Exception):
    """用户可读的提取错误。"""


# ---------------------------------------------------------------------------
# 最小 ASN.1 DER 解析（iOS keychain 记录）
# ---------------------------------------------------------------------------
def _read_tlv(data: bytes, offset: int = 0) -> tuple[int, int, int]:
    """返回 (tag, value_start, value_end)；只支持 definite length。"""
    if offset >= len(data):
        raise ValueError("DER 数据提前结束")
    tag = data[offset]
    offset += 1
    if offset >= len(data):
        raise ValueError("DER 长度缺失")
    first = data[offset]
    offset += 1
    if first < 0x80:
        length = first
    else:
        count = first & 0x7F
        if count == 0 or count > 4 or offset + count > len(data):
            raise ValueError("不支持的 DER 长度编码")
        length = int.from_bytes(data[offset : offset + count], "big")
        offset += count
    end = offset + length
    if end > len(data):
        raise ValueError("DER 数据长度越界")
    return tag, offset, end


def _decode_der_scalar(tag: int, raw: bytes) -> Any:
    if tag == 0x04:  # OCTET STRING
        return raw
    if tag in (0x0C, 0x13, 0x14, 0x16, 0x1A):  # UTF8/Printable/T61/IA5/Visible
        return raw.decode("utf-8", errors="replace")
    if tag == 0x02:
        return int.from_bytes(raw, "big", signed=bool(raw and raw[0] & 0x80))
    if tag == 0x01:
        return raw != b"\x00"
    if tag == 0x05:
        return None
    return raw


def parse_der_record(data: bytes) -> dict[str, Any]:
    """解析 iOS keychain 备份记录：SEQUENCE/SET of SEQUENCE {key, value}。"""
    outer_tag, start, end = _read_tlv(data, 0)
    if outer_tag not in (0x30, 0x31):
        raise ValueError("不是预期的 DER 记录集合")
    if end != len(data):
        raise ValueError("DER 记录末尾有额外数据")
    result: dict[str, Any] = {}
    pos = start
    while pos < end:
        item_tag, item_start, item_end = _read_tlv(data, pos)
        if item_tag != 0x30:
            raise ValueError("DER 记录项不是 SEQUENCE")
        k_tag, k_start, k_end = _read_tlv(data, item_start)
        if k_end >= item_end:
            raise ValueError("DER 记录项缺少值")
        v_tag, v_start, v_end = _read_tlv(data, k_end)
        if v_end != item_end:
            raise ValueError("DER 记录项有额外字段")
        key = _decode_der_scalar(k_tag, data[k_start:k_end])
        if not isinstance(key, str):
            raise ValueError("DER 记录键不是字符串")
        value: Any
        if v_tag & 0x20:  # constructed：保留完整 TLV，调用方通常不需要
            value = data[k_end:item_end]
        else:
            value = _decode_der_scalar(v_tag, data[v_start:v_end])
        result[key] = value
        pos = item_end
    return result


# ---------------------------------------------------------------------------
# Apple 空 IV AES-GCM（iOS 备份 keychain blob）
# ---------------------------------------------------------------------------
def _xor(a: bytes, b: bytes) -> bytes:
    return bytes(x ^ y for x, y in zip(a, b))


def _gf_mul(x: int, y: int) -> int:
    z = 0
    v = y
    for i in range(127, -1, -1):
        if (x >> i) & 1:
            z ^= v
        if v & 1:
            v = (v >> 1) ^ 0xE1000000000000000000000000000000
        else:
            v >>= 1
    return z


def _ghash(h_int: int, aad: bytes, ciphertext: bytes) -> bytes:
    y = 0
    for data in (aad, ciphertext):
        for i in range(0, len(data), 16):
            block = data[i : i + 16]
            if len(block) < 16:
                block += b"\x00" * (16 - len(block))
            y = _gf_mul(y ^ int.from_bytes(block, "big"), h_int)
    lengths = ((len(aad) * 8) << 64) | (len(ciphertext) * 8)
    y = _gf_mul(y ^ lengths, h_int)
    return y.to_bytes(16, "big")


def _inc32(counter: int) -> int:
    return (counter & ~0xFFFFFFFF) | ((counter + 1) & 0xFFFFFFFF)


def _blank_iv_gcm_decrypt(key: bytes, edata: bytes, aad: bytes = b"") -> bytes:
    """解密 Apple 的空白 IV GCM：J0=0^128，标签附在密文末尾。"""
    from Crypto.Cipher import AES

    if len(key) != 32:
        raise ValueError("AES-256 密钥长度不正确")
    if len(edata) < 16:
        raise ValueError("keychain 密文过短")
    ciphertext, tag = edata[:-16], edata[-16:]
    ecb = AES.new(key, AES.MODE_ECB)
    h_int = int.from_bytes(ecb.encrypt(b"\x00" * 16), "big")
    tag_mask = ecb.encrypt(b"\x00" * 16)
    expected = _xor(_ghash(h_int, aad, ciphertext), tag_mask)
    if not hmac.compare_digest(expected, tag):
        raise ValueError("keychain 密文认证失败")
    out = bytearray()
    counter = 0
    for i in range(0, len(ciphertext), 16):
        block = ciphertext[i : i + 16]
        counter = _inc32(counter)
        stream = ecb.encrypt(counter.to_bytes(16, "big"))
        out.extend(_xor(block, stream[: len(block)]))
    return bytes(out)


def decrypt_keychain_blob(blob: bytes, class_keys: dict[int, bytes]) -> bytes:
    """解密 keychain-backup.plist 中一个 genp 项的 v_Data。"""
    if len(blob) < 12:
        raise ValueError("keychain 数据头不完整")
    version, class_id, wrapped_len = struct.unpack_from("<III", blob, 0)
    if version != 3:
        raise ValueError(f"不支持的 keychain blob 版本 {version}")
    if 12 + wrapped_len > len(blob):
        raise ValueError("keychain wrapped key 长度越界")
    wrapped = blob[12 : 12 + wrapped_len]
    edata = blob[12 + wrapped_len :]
    kek = class_keys.get(class_id)
    if not kek:
        raise ValueError(f"备份 keybag 中没有保护类 {class_id} 的密钥")
    try:
        from iphone_backup_decrypt.utils import aes_unwrap

        key = aes_unwrap(key_encryption_key=kek, wrapped_key=wrapped)
    except Exception as exc:  # noqa: BLE001 - 转成可读错误
        raise ValueError(f"解包 keychain 数据密钥失败: {exc}") from exc
    if not isinstance(key, (bytes, bytearray)) or len(key) != 32:
        raise ValueError("解包得到的 keychain 密钥长度不正确")
    return _blank_iv_gcm_decrypt(bytes(key), edata)


# ---------------------------------------------------------------------------
# 读取并校验原 App 数据
# ---------------------------------------------------------------------------
def printable_ascii(data: bytes) -> str:
    return "".join(chr(b) for b in data if 0x20 <= b <= 0x7E)


def _decode_text(value: Any) -> str:
    if isinstance(value, bytes):
        return value.decode("utf-8", errors="strict")
    if isinstance(value, str):
        return value
    raise ExtractError("keychain 字段类型异常")


def find_keychain_item(plist_bytes: bytes, service: str, class_keys: dict[int, bytes]) -> bytes:
    """在 keychain-backup.plist 中找到 service=account=service 的 genp 项并解密。"""
    plist = plistlib.loads(plist_bytes)
    if not isinstance(plist, dict):
        raise ExtractError("keychain-backup.plist 格式不正确")
    groups = []
    for key, value in plist.items():
        if isinstance(value, list):
            for item in value:
                if isinstance(item, dict):
                    groups.append((key, item))
    decoded: list[tuple[str, str, str, bytes]] = []
    last_error: Exception | None = None
    for _group, item in groups:
        blob = item.get("v_Data")
        if not isinstance(blob, (bytes, bytearray)):
            continue
        try:
            plain = decrypt_keychain_blob(bytes(blob), class_keys)
            record = parse_der_record(plain)
            acct = _decode_text(record.get("acct", ""))
            svce = _decode_text(record.get("svce", ""))
            agrp = _decode_text(record.get("agrp", "")) if "agrp" in record else ""
            secret = record.get("v_Data")
            if not isinstance(secret, (bytes, bytearray)):
                continue
            decoded.append((acct, svce, agrp, bytes(secret)))
        except Exception as exc:  # noqa: BLE001 - 非目标项可能属于其他格式
            last_error = exc
            continue
    matches = [x for x in decoded if x[0] == service and x[1] == service]
    if not matches:
        matches = [x for x in decoded if x[0] == service or x[1] == service]
    if not matches:
        detail = f"（最后一项解析错误：{last_error}）" if last_error and not decoded else ""
        raise ExtractError("备份的 keychain 中没有找到该钥匙的 INGEEK 通用密码项" + detail)
    # 同一 service 若出现在多个访问组，优先原哪吒 App 的组。
    preferred = [x for x in matches if "com.hozon.sales.app" in x[2]]
    chosen = (preferred or matches)[0]
    secret = chosen[3]
    if not secret or len(secret) > MAX_KEYCHAIN_BYTES:
        raise ExtractError("keychain 钥匙项为空或大小异常")
    return secret


def find_ble_id(prefs: dict[str, Any]) -> str:
    colon = re.compile(r"^[0-9A-Fa-f]{2}(?::[0-9A-Fa-f]{2}){5,}$")
    candidates: list[tuple[int, str]] = []
    for key, value in prefs.items():
        if not isinstance(value, str):
            continue
        text = value.strip()
        is_mac = bool(colon.fullmatch(text))
        has_ble = "ble" in str(key).lower()
        if is_mac or has_ble:
            normalized = text.replace(":", "").upper()
            if re.fullmatch(r"[0-9A-F]{6,64}", normalized):
                score = (2 if has_ble else 0) + (1 if is_mac else 0)
                candidates.append((score, normalized))
    if not candidates:
        raise ExtractError("原 App 偏好设置中未找到 BLE ID")
    candidates.sort(key=lambda x: x[0], reverse=True)
    best = candidates[0][0]
    top = {x[1] for x in candidates if x[0] == best}
    if len(top) != 1:
        raise ExtractError("原 App 偏好设置中有多个 BLE ID 候选，无法唯一确定")
    return next(iter(top))


def extract_profile(prefs: dict[str, Any], info_data: bytes, service: str) -> dict[str, str]:
    info_text = printable_ascii(info_data)
    vin = ""
    pref_vin = prefs.get("kPeps_VIN")
    if isinstance(pref_vin, str):
        candidate = pref_vin.strip().upper()
        if re.fullmatch(r"[A-HJ-NPR-Z0-9]{17}", candidate) and candidate in info_text:
            vin = candidate
    if not vin:
        candidates = []
        for match in re.findall(r"[A-HJ-NPR-Z0-9]{17}", info_text):
            letters = sum(c.isalpha() for c in match)
            digits = sum(c.isdigit() for c in match)
            if letters >= 3 and digits >= 3:
                candidates.append(match)
        unique = sorted(set(candidates))
        if len(unique) == 1:
            vin = unique[0]
        elif len(unique) > 1:
            raise ExtractError("TA _info 中有多个 VIN 候选，无法唯一确定")
    if not vin:
        raise ExtractError("未能从 TA _info / 偏好设置确定 VIN")
    if not service.endswith(vin):
        raise ExtractError("TA 文件名中的 service 与 VIN 不匹配")
    prefix = service[: -len(vin)]
    if prefix.endswith("20"):
        prefix = prefix[:-2]
    user_id = prefix
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,128}", user_id):
        raise ExtractError("无法从 service 推导 userId")
    mobiles = re.findall(r"1[3-9][0-9]{9}", info_text)
    if not mobiles:
        raise ExtractError("未能从 TA _info 中读取绑定手机号")
    model_raw = prefs.get("kCarModelCode")
    if not isinstance(model_raw, str) or not model_raw.strip():
        raise ExtractError("原 App 偏好设置中缺少车型代码 kCarModelCode")
    model = model_raw.strip().split("-", 1)[0]
    if not re.fullmatch(r"[A-Za-z0-9._-]{1,32}", model):
        raise ExtractError("车型代码格式异常")
    ble_id = find_ble_id(prefs)
    expected_service = f"{user_id}20{vin}"
    if service != expected_service:
        raise ExtractError("service 与 userId / VIN 不匹配")
    return {
        "vin": vin,
        "bleId": ble_id,
        "vehicleModel": model,
        "userId": user_id,
        "mobile": mobiles[0],
        "service": service,
    }


def _canonical_json(body: dict[str, Any]) -> bytes:
    """与 NSJSONSerialization(NSJSONWritingSortedKeys) 一致的紧凑 JSON。

    Apple 默认把正斜杠转义为 \\/；Python json 不转义，因此需显式处理，
    否则含 / 的 base64 数据会导致 App 侧 SHA-256 校验失败。
    """
    text = json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return text.replace("/", "\\/").encode("utf-8")


def build_backup(profile: dict[str, str], ta_files: dict[str, bytes], keychain_data: bytes) -> bytes:
    for suffix in ("key", "info", "edf"):
        data = ta_files.get(suffix)
        if not isinstance(data, bytes) or not data or len(data) > MAX_TA_BYTES:
            raise ExtractError(f"TA 文件 {suffix} 缺失或大小异常")
    if profile["vin"].encode() not in ta_files["info"]:
        raise ExtractError("TA _info 与 VIN 不匹配")
    if not keychain_data or len(keychain_data) > MAX_KEYCHAIN_BYTES:
        raise ExtractError("Keychain 钥匙项缺失或大小异常")
    body = {
        "profile": profile,
        "ta": {k: base64.b64encode(ta_files[k]).decode("ascii") for k in ("key", "info", "edf")},
        "keychain": {"service": profile["service"], "data": base64.b64encode(keychain_data).decode("ascii")},
    }
    canonical = _canonical_json(body)
    root = {
        "format": FORMAT,
        "version": VERSION,
        "exportedAt": _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "generator": "ingeekkey-extract",
        "body": body,
        "sha256": hashlib.sha256(canonical).hexdigest(),
    }
    out = json.dumps(root, ensure_ascii=False, indent=2, sort_keys=True).encode("utf-8")
    if len(out) > MAX_BACKUP_BYTES:
        raise ExtractError("生成的备份超过 512KB 上限")
    return out


def decode_backup(data: bytes) -> tuple[dict[str, str], dict[str, bytes], bytes]:
    """校验并解码 .ingeekkey（与 App 端 IngeekKeyBackup 格式兼容）。"""
    if not data or len(data) > MAX_BACKUP_BYTES:
        raise ExtractError("备份文件为空或超过 512KB 上限")
    try:
        root = json.loads(data.decode("utf-8"))
    except Exception as exc:  # noqa: BLE001
        raise ExtractError(f"备份文件不是有效的 JSON: {exc}") from exc
    if not isinstance(root, dict) or root.get("format") != FORMAT:
        raise ExtractError("这不是哪吒数字钥匙备份文件")
    if root.get("version") != VERSION:
        raise ExtractError("不支持的钥匙备份版本")
    body = root.get("body")
    if not isinstance(body, dict):
        raise ExtractError("备份内容缺失")
    checksum = root.get("sha256")
    if not isinstance(checksum, str) or len(checksum) != 64:
        raise ExtractError("备份校验值缺失")
    if not hmac.compare_digest(checksum.lower(), hashlib.sha256(_canonical_json(body)).hexdigest()):
        raise ExtractError("备份文件校验失败，文件可能已损坏或被修改")
    raw_profile = body.get("profile")
    if not isinstance(raw_profile, dict):
        raise ExtractError("备份配置缺失")
    keys = ("vin", "bleId", "vehicleModel", "userId", "mobile", "service")
    profile: dict[str, str] = {}
    for key in keys:
        value = raw_profile.get(key)
        if not isinstance(value, str) or not value.strip():
            raise ExtractError(f"备份配置字段 {key} 缺失或类型错误")
        profile[key] = value.strip()
    profile["vin"] = profile["vin"].upper()
    profile["bleId"] = profile["bleId"].replace(":", "").upper()
    if not re.fullmatch(r"[A-HJ-NPR-Z0-9]{17}", profile["vin"]):
        raise ExtractError("备份中的 VIN 格式不正确")
    if not re.fullmatch(r"[0-9A-F]{6,64}", profile["bleId"]):
        raise ExtractError("备份中的 BLE ID 格式不正确")
    if not re.fullmatch(r"[A-Za-z0-9._-]{1,32}", profile["vehicleModel"]):
        raise ExtractError("备份中的车型代码格式不正确")
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,128}", profile["userId"]):
        raise ExtractError("备份中的 userId 格式不正确")
    if not re.fullmatch(r"1[3-9][0-9]{9}", profile["mobile"]):
        raise ExtractError("备份中的手机号格式不正确")
    if profile["service"] != f"{profile['userId']}20{profile['vin']}":
        raise ExtractError("备份中的 service 与 userId / VIN 不匹配")
    raw_ta = body.get("ta")
    if not isinstance(raw_ta, dict):
        raise ExtractError("备份缺少 TA 文件")
    ta: dict[str, bytes] = {}
    for suffix in ("key", "info", "edf"):
        encoded = raw_ta.get(suffix)
        if not isinstance(encoded, str):
            raise ExtractError(f"备份缺少 TA 文件：{suffix}")
        try:
            decoded = base64.b64decode(encoded, validate=True)
        except Exception as exc:  # noqa: BLE001
            raise ExtractError(f"TA 文件 {suffix} base64 无效") from exc
        if not decoded or len(decoded) > MAX_TA_BYTES:
            raise ExtractError(f"TA 文件 {suffix} 大小异常")
        ta[suffix] = decoded
    if profile["vin"].encode() not in ta["info"]:
        raise ExtractError("备份中的 TA _info 与 VIN 不匹配")
    raw_kc = body.get("keychain")
    if not isinstance(raw_kc, dict) or raw_kc.get("service") != profile["service"]:
        raise ExtractError("备份中的 Keychain 服务标识不匹配")
    encoded_secret = raw_kc.get("data")
    if not isinstance(encoded_secret, str):
        raise ExtractError("备份缺少 Keychain 钥匙项")
    try:
        secret = base64.b64decode(encoded_secret, validate=True)
    except Exception as exc:  # noqa: BLE001
        raise ExtractError("Keychain 钥匙项 base64 无效") from exc
    if not secret or len(secret) > MAX_KEYCHAIN_BYTES:
        raise ExtractError("Keychain 钥匙项大小异常")
    return profile, ta, secret


def _query_files(backup: Any, sql: str, params: tuple[Any, ...] = ()) -> list[sqlite3.Row]:
    with backup.manifest_db_cursor() as cur:
        cur.execute(sql, params)
        return list(cur.fetchall())


def _extract_named_file(backup: Any, relative_path: str, domain: str) -> bytes | None:
    try:
        data = backup.extract_file_as_bytes(relative_path, domain_like=domain)
        return bytes(data) if data is not None else None
    except Exception:  # noqa: BLE001 - 文件不存在时由上层给出汇总错误
        return None


def _select_ta_service(backup: Any, preferred_vin: str, requested: str | None) -> tuple[str, str]:
    rows = _query_files(
        backup,
        "SELECT domain, relativePath FROM Files WHERE relativePath LIKE 'Documents/ta/%' "
        "AND (domain LIKE '%com.hozon.sales.app%' OR domain LIKE '%com.hozon.car%')",
    )
    groups: dict[tuple[str, str], set[str]] = {}
    for row in rows:
        domain, rel = str(row[0]), str(row[1])
        m = re.fullmatch(r"Documents/ta/(.+)_(key|info|edf)", rel)
        if m:
            groups.setdefault((domain, m.group(1)), set()).add(m.group(2))
    complete = [(d, s) for (d, s), suffixes in groups.items() if suffixes == {"key", "info", "edf"}]
    if requested:
        complete = [(d, s) for d, s in complete if s == requested]
    if not complete:
        raise ExtractError("备份中没有找到完整的 Documents/ta/<service>_key|_info|_edf 三件套")
    if len(complete) == 1:
        return complete[0]
    matching = [(d, s) for d, s in complete if s.endswith(preferred_vin)]
    if len(matching) == 1:
        return matching[0]
    raise ExtractError("备份中有多套 TA 文件；请用 --service 指定完整的 service 标识")


def extract_from_backup(backup_dir: Path, password: str, requested_service: str | None = None) -> tuple[bytes, dict[str, Any]]:
    if not backup_dir.is_dir():
        raise ExtractError(f"备份目录不存在: {backup_dir}")
    manifest_plist = backup_dir / "Manifest.plist"
    manifest_db = backup_dir / "Manifest.db"
    if not manifest_plist.is_file() or not manifest_db.is_file():
        raise ExtractError("这不是完整的 iPhone 本地备份目录（缺少 Manifest.plist / Manifest.db）")
    try:
        with manifest_plist.open("rb") as fh:
            manifest = plistlib.load(fh)
    except Exception as exc:  # noqa: BLE001
        raise ExtractError(f"读取 Manifest.plist 失败: {exc}") from exc
    if not isinstance(manifest, dict) or not manifest.get("IsEncrypted"):
        raise ExtractError("该本地备份未加密。请在 Finder / Apple Devices / iTunes 勾选“加密本地备份”后重新完整备份；未加密备份不包含可用的钥匙数据。")

    try:
        from iphone_backup_decrypt import EncryptedBackup
    except Exception as exc:  # noqa: BLE001
        raise ExtractError("缺少依赖 iphone_backup_decrypt，请先运行: pip install -r tools/requirements.txt") from exc

    try:
        backup = EncryptedBackup(backup_directory=str(backup_dir), passphrase=password)
        backup.test_decryption()
    except Exception as exc:  # noqa: BLE001
        raise ExtractError(f"无法解锁备份：请确认密码正确且备份完整（{type(exc).__name__}: {exc}）") from exc

    # 偏好设置：优先原 App 域，找不到时在 Manifest 中按文件名定位。
    prefs_rel = "Library/Preferences/com.hozon.sales.app.plist"
    prefs_bytes = _extract_named_file(backup, prefs_rel, APP_DOMAIN)
    if prefs_bytes is None:
        rows = _query_files(
            backup,
            "SELECT domain, relativePath FROM Files WHERE relativePath = ? AND domain LIKE '%hozon%'",
            (prefs_rel,),
        )
        for row in rows:
            prefs_bytes = _extract_named_file(backup, str(row[1]), str(row[0]))
            if prefs_bytes is not None:
                break
    if prefs_bytes is None:
        raise ExtractError("备份中找不到哪吒汽车 App 的偏好设置（com.hozon.sales.app.plist）。请确认原手机装有并登录过原版哪吒汽车 App，且本次为包含 App 数据的加密本地备份。")
    try:
        prefs = plistlib.loads(prefs_bytes)
    except Exception as exc:  # noqa: BLE001
        raise ExtractError(f"解析原 App 偏好设置失败: {exc}") from exc
    if not isinstance(prefs, dict):
        raise ExtractError("原 App 偏好设置格式异常")

    # 先确定 VIN 候选（用于多套 TA 时筛选），再做 TA 选择。
    pref_vin = prefs.get("kPeps_VIN")
    pref_vin = pref_vin.strip().upper() if isinstance(pref_vin, str) else ""
    domain, service = _select_ta_service(backup, pref_vin, requested_service)
    ta_files: dict[str, bytes] = {}
    for suffix in ("key", "info", "edf"):
        data = _extract_named_file(backup, f"Documents/ta/{service}_{suffix}", domain)
        if data is None or not data:
            raise ExtractError(f"无法读取 TA 文件 {suffix}")
        if len(data) > MAX_TA_BYTES:
            raise ExtractError(f"TA 文件 {suffix} 超过 128KB 上限")
        ta_files[suffix] = data
    profile = extract_profile(prefs, ta_files["info"], service)

    # 读取并解密 KeychainDomain/keychain-backup.plist 中匹配的 genp 项。
    keychain_bytes = _extract_named_file(backup, "keychain-backup.plist", "KeychainDomain")
    if keychain_bytes is None:
        raise ExtractError("备份中没有 keychain-backup.plist；请使用加密本地备份，且不要删除备份中的 Keychain 数据。")
    class_keys = getattr(getattr(backup, "keybag", None), "classes_keys", None)
    if not isinstance(class_keys, dict) or not class_keys:
        raise ExtractError("无法从备份 keybag 取得 keychain 解密密钥")
    secret = find_keychain_item(keychain_bytes, service, class_keys)
    blob = build_backup(profile, ta_files, secret)
    return blob, {"profile": profile, "ta_sizes": {k: len(v) for k, v in ta_files.items()}, "keychain_length": len(secret)}


def _mask(value: str, keep: int = 4) -> str:
    if len(value) <= keep * 2:
        return value[:1] + "…" + value[-1:]
    return value[:keep] + "…" + value[-keep:]


def _atomic_write_private(path: Path, data: bytes, overwrite: bool) -> None:
    if path.exists() and not overwrite:
        raise ExtractError(f"输出文件已存在：{path}（如确认覆盖请加 --force）")
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=".ingeekkey-", suffix=".tmp", dir=str(path.parent))
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(data)
            fh.flush()
            os.fsync(fh.fileno())
        try:
            os.chmod(tmp_name, 0o600)
        except OSError:
            pass
        os.replace(tmp_name, path)
        try:
            os.chmod(path, 0o600)
        except OSError:
            pass
    except Exception:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        raise


def _read_password(from_stdin: bool) -> str:
    if from_stdin:
        password = sys.stdin.readline().rstrip("\r\n")
    else:
        if not sys.stdin.isatty():
            raise ExtractError("当前不是交互终端，请通过 --password-stdin 从标准输入提供备份密码")
        password = getpass.getpass("加密本地备份的密码: ")
    if not password:
        raise ExtractError("备份密码不能为空")
    return password


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="从 iPhone 加密本地备份提取哪吒汽车原 App 的蓝牙钥匙，生成接收版可导入的 .ingeekkey 文件。",
        epilog="示例: python extract_ingeekkey.py --backup ~/Library/Application\\ Support/MobileSync/Backup/<UDID> --out 哪吒钥匙备份.ingeekkey",
    )
    parser.add_argument("--backup", required=True, type=Path, help="iPhone 加密本地备份目录（包含 Manifest.plist 和 Manifest.db）")
    parser.add_argument("--out", required=True, type=Path, help="输出的 .ingeekkey 文件路径")
    parser.add_argument("--service", help="备份中有多套 TA 时，指定完整 service（一般不需要）")
    parser.add_argument("--password-stdin", action="store_true", help="从标准输入读取备份密码（脚本自动化；避免命令行明文密码）")
    parser.add_argument("--force", action="store_true", help="允许覆盖已存在的输出文件")
    args = parser.parse_args(argv)
    try:
        password = _read_password(args.password_stdin)
        blob, info = extract_from_backup(args.backup.expanduser(), password, args.service)
        out_path = args.out.expanduser()
        if out_path.suffix.lower() != ".ingeekkey":
            raise ExtractError("输出文件名建议使用 .ingeekkey 后缀")
        _atomic_write_private(out_path, blob, args.force)
        profile = info["profile"]
        print("提取成功：已生成哪吒钥匙备份（含密钥，请妥善保管，不要上传或发给他人）。")
        print(f"  VIN: {_mask(profile['vin'])}  车型: {profile['vehicleModel']}  BLE ID: {_mask(profile['bleId'])}")
        print(f"  TA 文件大小: key={info['ta_sizes']['key']} info={info['ta_sizes']['info']} edf={info['ta_sizes']['edf']} 字节；Keychain 钥匙项: {info['keychain_length']} 字节")
        print(f"  输出: {out_path}  ({len(blob)} 字节, SHA-256 {hashlib.sha256(blob).hexdigest()})")
        return 0
    except ExtractError as exc:
        print(f"提取失败：{exc}", file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        print("已取消。", file=sys.stderr)
        return 130


if __name__ == "__main__":
    raise SystemExit(main())
