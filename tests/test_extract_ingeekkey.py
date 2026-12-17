#!/usr/bin/env python3
"""离线单元测试：不包含任何真实钥匙、备份或个人数据。"""
from __future__ import annotations

import base64
import hashlib
import json
import os
import plistlib
import struct
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import extract_ingeekkey as ex  # noqa: E402
from Crypto.Cipher import AES  # noqa: E402


def _tlv(tag: int, content: bytes) -> bytes:
    n = len(content)
    if n < 128:
        length = bytes([n])
    else:
        raw = n.to_bytes((n.bit_length() + 7) // 8, "big")
        length = bytes([0x80 | len(raw)]) + raw
    return bytes([tag]) + length + content


def _record(fields: list[tuple[int, bytes, int]]) -> bytes:
    parts = []
    for key_tag, key, value_tag in fields:
        parts.append(_tlv(0x30, _tlv(key_tag, key) + _tlv(value_tag, b"")))
    # caller patches values through helper below; simpler dedicated builder:
    return _tlv(0x30, b"".join(parts))


def _der_record(items: list[tuple[str, bytes, int, int]]) -> bytes:
    """items: (key, value_bytes, key_tag, value_tag)."""
    chunks = []
    for key, value, key_tag, value_tag in items:
        chunks.append(_tlv(0x30, _tlv(key_tag, key.encode()) + _tlv(value_tag, value)))
    return _tlv(0x30, b"".join(chunks))


def _aes_wrap(kek: bytes, key: bytes) -> bytes:
    aes = AES.new(kek, AES.MODE_ECB)
    n = len(key) // 8
    a = 0xA6A6A6A6A6A6A6A6
    r = [key[i * 8 : (i + 1) * 8] for i in range(n)]
    for j in range(6):
        for i in range(1, n + 1):
            b = aes.encrypt(a.to_bytes(8, "big") + r[i - 1])
            a = int.from_bytes(b[:8], "big") ^ (n * j + i)
            r[i - 1] = b[8:]
    return a.to_bytes(8, "big") + b"".join(r)


def _gcm_encrypt_blank(key: bytes, plaintext: bytes, aad: bytes = b"") -> bytes:
    aes = AES.new(key, AES.MODE_ECB)
    h_int = int.from_bytes(aes.encrypt(b"\x00" * 16), "big")
    tag_mask = aes.encrypt(b"\x00" * 16)
    out = bytearray()
    counter = 0
    for i in range(0, len(plaintext), 16):
        block = plaintext[i : i + 16]
        counter = ex._inc32(counter)
        stream = aes.encrypt(counter.to_bytes(16, "big"))
        out.extend(ex._xor(block, stream[: len(block)]))
    ciphertext = bytes(out)
    tag = ex._xor(ex._ghash(h_int, aad, ciphertext), tag_mask)
    return ciphertext + tag


class ExtractTests(unittest.TestCase):
    def setUp(self) -> None:
        self.class_keys = {0x67656E70: os.urandom(32)}  # CLAS ASCII "genp"
        self.service = "unit_test_user_20UNTKVN00000000000"
        self.secret = bytes(range(28))
        self.record = _der_record(
            [
                ("acct", self.service.encode(), 0x0C, 0x0C),
                ("svce", self.service.encode(), 0x0C, 0x0C),
                ("agrp", b"TEAM.com.hozon.sales.app", 0x0C, 0x0C),
                ("v_Data", self.secret, 0x0C, 0x04),
            ]
        )

    def test_parse_der_record(self) -> None:
        rec = ex.parse_der_record(self.record)
        self.assertEqual(rec["acct"], self.service)
        self.assertEqual(rec["svce"], self.service)
        self.assertEqual(rec["agrp"], "TEAM.com.hozon.sales.app")
        self.assertEqual(rec["v_Data"], self.secret)
        with self.assertRaises(ValueError):
            ex.parse_der_record(b"\x30\x05\x02\x01\x01")

    def test_blank_iv_gcm_roundtrip_and_tamper(self) -> None:
        key = os.urandom(32)
        for length in (0, 1, 15, 16, 17, 31, 64, 333):
            plain = os.urandom(length)
            blob = _gcm_encrypt_blank(key, plain)
            self.assertEqual(ex._blank_iv_gcm_decrypt(key, blob), plain)
        blob = bytearray(_gcm_encrypt_blank(key, b"secret payload"))
        blob[0] ^= 1
        with self.assertRaises(ValueError):
            ex._blank_iv_gcm_decrypt(key, bytes(blob))

    def test_keychain_blob_and_plist_lookup(self) -> None:
        data_key = os.urandom(32)
        wrapped = _aes_wrap(self.class_keys[0x67656E70], data_key)
        edata = _gcm_encrypt_blank(data_key, self.record)
        blob = struct.pack("<III", 3, 0x67656E70, len(wrapped)) + wrapped + edata
        self.assertEqual(ex.decrypt_keychain_blob(blob, self.class_keys), self.record)
        plist = {"genp": [{"v_Data": blob, "v_PersistentRef": b"x"}]}
        got = ex.find_keychain_item(plistlib.dumps(plist), self.service, self.class_keys)
        self.assertEqual(got, self.secret)
        with self.assertRaises(ex.ExtractError):
            ex.find_keychain_item(plistlib.dumps(plist), "other_service", self.class_keys)

    def test_profile_and_backup(self) -> None:
        vin = "UNTKVN00000000000"
        service = "user_12320" + vin
        info = f"prefix\x00{vin}\x00tel:13800138000\x00suffix".encode()
        prefs = {
            "kPeps_VIN": vin,
            "kCarModelCode": "EP12-ABCD",
            "kPeps_BLEID": "aa:bb:cc:dd:ee:ff",
        }
        profile = ex.extract_profile(prefs, info, service)
        self.assertEqual(profile, {
            "vin": vin,
            "bleId": "AABBCCDDEEFF",
            "vehicleModel": "EP12",
            "userId": "user_123",
            "mobile": "13800138000",
            "service": service,
        })
        ta = {"key": b"key-bytes", "info": info, "edf": b"edf-bytes"}
        backup = ex.build_backup(profile, ta, self.secret)
        root = json.loads(backup)
        self.assertEqual(root["format"], ex.FORMAT)
        self.assertEqual(root["version"], 1)
        canonical = json.dumps(root["body"], sort_keys=True, separators=(",", ":"), ensure_ascii=False).replace("/", "\\/").encode()
        self.assertEqual(root["sha256"], hashlib.sha256(canonical).hexdigest())
        decoded_profile, decoded_ta, decoded_secret = ex.decode_backup(backup)
        self.assertEqual(decoded_profile, profile)
        self.assertEqual(decoded_ta, ta)
        self.assertEqual(decoded_secret, self.secret)
        tampered = backup.replace(b'"EP12"', b'"EP13"', 1)
        with self.assertRaises(ex.ExtractError):
            ex.decode_backup(tampered)
        self.assertEqual(base64.b64decode(root["body"]["ta"]["key"]), ta["key"])
        self.assertEqual(base64.b64decode(root["body"]["keychain"]["data"]), self.secret)
        self.assertEqual(root["body"]["keychain"]["service"], service)
        with self.assertRaises(ex.ExtractError):
            ex.build_backup(profile, {"key": b"k", "info": b"no vin here", "edf": b"e"}, self.secret)

    def test_unencrypted_backup_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            d = Path(td)
            (d / "Manifest.plist").write_bytes(plistlib.dumps({"IsEncrypted": False}))
            (d / "Manifest.db").write_bytes(b"")
            with self.assertRaises(ex.ExtractError) as ctx:
                ex.extract_from_backup(d, "not-used")
            self.assertIn("未加密", str(ctx.exception))

    def test_atomic_write_permissions(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "out.ingeekkey"
            ex._atomic_write_private(p, b"abc", False)
            self.assertEqual(p.read_bytes(), b"abc")
            if os.name == "posix":
                self.assertEqual(p.stat().st_mode & 0o777, 0o600)
            with self.assertRaises(ex.ExtractError):
                ex._atomic_write_private(p, b"def", False)
            ex._atomic_write_private(p, b"def", True)
            self.assertEqual(p.read_bytes(), b"def")


if __name__ == "__main__":
    unittest.main(verbosity=2)
