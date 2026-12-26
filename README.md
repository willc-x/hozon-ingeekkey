# hozon-ingeekkey

哪吒汽车（哪吒 V）蓝牙数字钥匙的离线迁移工具与使用说明。

本仓库提供两个 App 版本：旧手机上的 **哪吒提取钥匙**（从原哪吒汽车 App 提取并导出 `.ingeekkey`）和新手机上的 **哪吒钥匙**（导入 `.ingeekkey` 并连接车辆）；同时提供从 iPhone 加密本地备份中提取钥匙数据的脚本。不包含任何人的真实钥匙、VIN、手机号、Team ID 或签名证书。

> 仅用于你自己的车辆和账号。`.ingeekkey` 含有可直接连接车辆的密钥材料，请勿上传、公开或发给他人。本项目与合众新能源 / 哪吒汽车官方无关，不提供车控云端申请、激活或分享服务。

## 两个版本

| 版本 | 用途 | 获取方式 | 安装条件 |
| --- | --- | --- | --- |
| **哪吒提取钥匙** 1.4.15 build 27 | 在已激活原车钥匙的旧手机上，从原哪吒汽车 App 提取蓝牙钥匙并保存在本机；设置页可导出 `.ingeekkey` 给新手机，内置「使用说明」 | 已构建 IPA：[`releases/哪吒提取钥匙-1.4.15.ipa`](releases/哪吒提取钥匙-1.4.15.ipa)（[Release v1.4.15](https://github.com/willc-x/hozon-ingeekkey/releases/tag/v1.4.15)） | **仅 TrollStore / 越狱环境**。包含读取原 App 容器与 Keychain 的私有 entitlements，不能用普通 Apple 证书直接重签安装 |
| **哪吒钥匙**（接收版）1.0.14 build 15 | 在新手机上导入 `.ingeekkey`，初始化并连接车辆；不扫描原 App、不需要原 App 仍在 | 已构建 IPA：[`releases/哪吒钥匙-1.0.14.ipa`](releases/哪吒钥匙-1.0.14.ipa)（[Release v1.0.14](https://github.com/willc-x/hozon-ingeekkey/releases/tag/v1.0.14)） | **普通 Apple 证书签名**安装；无 TrollStore/越狱也可用。ad-hoc IPA 不能直接安装，需自行重签 |

> **1.4.15 / 1.0.14 更新**：优化蓝牙连接速度：打开 App 后立即初始化并连接（`viewDidLoad` 不再延迟 0.15 秒，SDK 初始化成功后 0.05 秒即连接，原 0.6 秒）；`attemptConnect` 直接调用 `connectVehicleWithProperty:`（移除原先 0.15 秒主队列延迟）；扫描未连接自动重试由 15 秒缩短为 8 秒。连接看门狗由每 2 秒加密为每 1 秒（仍保留连续两次 Down 判定）；失联后重连等待 1.5 秒→0.5 秒，连接失败重试 5 秒→1.5 秒，SDK 断开回调后重试 2 秒→0.8 秒，前台恢复强制重试最小间隔 3 秒→1 秒。其余功能沿用 1.4.14 / 1.0.13（车辆状态就绪门控、尾门圆钮开启后备箱、顶部与底部蓝牙图标拆分、蓝牙断连自愈、锁图标乐观更新、顶部常驻配对码与使用说明入口）。仅调整 App 侧时序，不修改 SDK 内部扫描或认证逻辑；已通过编译、ad-hoc 签名、Info/符号校验，尚未真机回归，请重点观察快速重试下连接是否稳定。

## 界面截图

以下为实机截图：浅色模式已连接（解锁状态）与深色模式（重连中，锁图标显示最近状态）：

<p>
  <img src="https://cdn.jsdelivr.net/gh/willc-x/hozon-ingeekkey@main/docs/screenshots/unlocked-light.webp" width="320" alt="浅色模式：已连接，解锁状态">
  <img src="https://cdn.jsdelivr.net/gh/willc-x/hozon-ingeekkey@main/docs/screenshots/locked-dark.png" width="320" alt="深色模式：重连中，锁图标为闭锁状态">
</p>

如果图片未显示，可直接打开：[浅色模式截图](https://cdn.jsdelivr.net/gh/willc-x/hozon-ingeekkey@main/docs/screenshots/unlocked-light.webp) · [深色模式截图](https://cdn.jsdelivr.net/gh/willc-x/hozon-ingeekkey@main/docs/screenshots/locked-dark.png)

> 两个 IPA 都不含任何人的个人钥匙材料。`哪吒提取钥匙` 只适用于 TrollStore/越狱设备；`哪吒钥匙` 适用于普通证书签名设备，需要先导入备份。

## 快速开始

### 1. 在旧 iPhone 上用「哪吒提取钥匙」导出 `.ingeekkey`

1. 在已安装原哪吒汽车 App、且原 App 内的蓝牙钥匙已激活并能在本机使用的旧 iPhone 上，通过 TrollStore/越狱环境安装 `releases/哪吒提取钥匙-1.4.15.ipa`。
2. 打开「哪吒提取钥匙」，允许蓝牙与定位权限。首次启动会从原哪吒汽车 App 读取钥匙配置、`Documents/ta` 三件套与 Keychain 项，保存到本 App 自己的存储；之后优先使用本机保存的配置。
3. 连接成功后，点右上角齿轮 →「设置」→「导出钥匙」，保存生成的 `IngeekKey-<VIN>-<时间>.ingeekkey`。设置页中的「使用说明」提供提取、配对、导出与日常使用说明。
4. 把备份文件通过 AirDrop、数据线或「文件」传到新 iPhone；`.ingeekkey` 含密钥，导入完成后可删除。

> 如果原 App 的钥匙项因 `ThisDeviceOnly` 等原因无法直接提取，或没有可用的 TrollStore 环境，可改用下一节的加密本地备份提取脚本。

### 2. 可选：从旧 iPhone 的加密本地备份提取 `.ingeekkey`

在 Mac 或 Windows 上用 **Finder / Apple Devices / iTunes** 给旧 iPhone 做一份**加密本地备份**（必须勾选「加密本地备份」，否则无法读取钥匙数据），然后用本仓库脚本提取：

```bash
# 只需要 Python 3.10+；建议在虚拟环境中运行
python3 -m venv .venv
source .venv/bin/activate        # Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r tools/requirements.txt

python tools/extract_ingeekkey.py \
  --backup "/path/to/MobileSync/Backup/<设备UDID>" \
  --out "我的哪吒钥匙.ingeekkey"
```

脚本会在终端提示输入备份密码，不会把密码写入命令历史。详细步骤（Mac 与 Windows 的备份位置、PowerShell 命令、常见错误）见 **[备份与提取教程](docs/BACKUP-AND-EXTRACT.md)**。

> 如果原 App 的钥匙项因 `ThisDeviceOnly` 等原因未进入本地备份，本脚本会明确报「未找到」；此时仍可在旧手机用 TrollStore 安装「哪吒提取钥匙」导出备份。

### 3. 在新 iPhone 安装「哪吒钥匙」并导入

1. 用你自己的普通 Apple 证书与 provisioning profile 重签 `releases/哪吒钥匙-1.0.14.ipa`（Sideloadly、AltStore/SideStore、Xcode 或你的签名工具均可；**不要**套用旧 TrollStore 私有 entitlements）。Bundle ID 为 `com.hozon.ingeekkey.receiver`。
2. 安装后首次打开，允许蓝牙与定位权限。
3. 点右上角齿轮 →「设置」→「导入钥匙」，选择上一步的 `.ingeekkey` 文件。设置页中的「使用说明」提供基本操作、配对步骤与项目主页。
4. App 导入后自动初始化并连接车辆；若系统弹出蓝牙配对请求，读取 App 顶部蓝色大字 **「蓝牙配对码：XXXXXX」** 手动输入并配对（旧版 1.0.2 起已真机验证）。
5. 如果之前已初始化过旧钥匙，App 会提示完全退出并重新打开后再连接。

详细说明见 **[哪吒钥匙使用说明](docs/INGEEK-RECEIVER.md)**；也可以直接在 App 内点右上角齿轮 →「设置」→「使用说明」查看。

## 工具与目录

- `tools/extract_ingeekkey.py`：从 iPhone 加密本地备份读取 `com.hozon.sales.app` 的偏好设置、`Documents/ta` 三件套与 `keychain-backup.plist`，解密并输出 `.ingeekkey`。纯 Python，支持 macOS / Windows / Linux；只读本地备份，不联网。
- `tools/requirements.txt`：Python 依赖（`iphone_backup_decrypt`、`pycryptodome`）。
- `tests/test_extract_ingeekkey.py`：离线单元测试（DER 解析、Apple 空 IV AES-GCM、Keychain 解密、备份校验、未加密备份拒绝等），不含真实数据。
- `releases/哪吒提取钥匙-1.4.15.ipa`：旧手机提取版 IPA（不含个人钥匙材料；仅 TrollStore/越狱）。
- `releases/哪吒钥匙-1.0.14.ipa`：新手机接收版 IPA（不含个人钥匙材料；普通证书签名专用）。
- `docs/`：备份提取教程与接收版使用说明。

## 安全与边界

- **`.ingeekkey` 是明文 JSON**：TA 三件套与 28 字节 Keychain 种子只是 Base64，`sha256` 只用于校验完整性，**不是加密**。请像保管车钥匙一样保管；导入完成后可删除文件并清空系统「最近删除」/临时目录。
- 本工具不绕过账号或车辆授权：它只提取**你自己已激活、已存在于你设备上的钥匙数据**，不能给无权限账号新增钥匙。首次开通、分享授权、配对码等仍遵循原厂流程。
- 跨设备后，新手机仍需与车端完成一次蓝牙配对；配对码来自本次 SDK 回调，App 顶部会常驻显示。
- 接收版只使用普通证书对应的 App ID/Keychain 默认访问组，不需要也不应该注入原团队私有权限。
- **验证边界**：接收版 IPA 已做本机签名/结构/版本/无个人数据校验，其中顶部配对码显示已在 1.0.2 真机验证，1.0.5 新增设置页「使用说明」入口；尾门圆钮开启后备箱已在接收版 1.0.12 上真机验证可单独开启（2026-12-26），提取版 1.4.15 沿用同一实现（`command=3`、`tag=9`、`timeout=10.0s`，失败/12 秒超时/断开回滚，待确认忽略重复点击）。1.4.15 与 1.0.14 沿用 1.4.12 / 1.0.11 的顶部与底部蓝牙图标拆分：顶部状态行使用 16pt 的 `Artwork/bluetooth_header.png`（6/64 描边，包内 SHA-256 `c7c67e8ac1da2eb52749bd5972dbf2f3d4f73738698974fc08223c0e811f8f8c`），右下角按钮使用 `Artwork/bluetooth.png`（3/64 标准描边，包内 SHA-256 `335c2339913c77c811743ab218b25fde0d8159eb82ed1a6bb31e5e817dbc0c4d`），并沿用 1.4.11/1.0.10 的顶部单蓝牙图标布局、1.4.9/1.0.8 的蓝牙断连自愈、1.4.8/1.0.7 的锁图标乐观更新和 1.4.7/1.0.6 的浅色模式徽标修复；提取版 1.4.15 已通过本机编译、ad-hoc 签名与 IPA 结构校验（含尾门相关符号与文案），尚未在新的提取环境中真机回归，其蓝牙连接、顶部配对码与既有解锁/闭锁指令逻辑沿用上一版已验证的代码；备份提取脚本已通过离线合成数据单元测试与 Foundation 解码兼容性校验，但**未在真实加密 iPhone 备份上端到端验证**（本仓库开发环境没有可用的真实备份样本）。不同 iOS 版本/原 App 更新可能导致备份结构或 Keychain 保护类变化；遇到失败请保留原始错误并谨慎处理，不要公开包含个人数据的备份。；1.4.15 / 1.0.14 新增连接速度优化（打开即初始化与连接、缩短重试与看门狗周期），已通过编译、ad-hoc 签名与结构校验，尚未真机回归；1.4.14 / 1.0.13 新增车辆状态就绪门控（BLE 链路连通后先显示「正在获取车辆状态…」，收到首个车辆状态上报后才显示「已连接」），已通过编译、ad-hoc 签名与结构校验，尚未真机回归。
- 本项目与哪吒汽车官方无关，不保证任何车型/系统版本可用；请仅在合法授权范围内对自己的车辆使用。

## License

本仓库自有脚本与文档采用 MIT License（见 [`LICENSE`](LICENSE)）；`IngeekDK` / `Ares` 等第三方框架及相关权利归原权利人所有。
