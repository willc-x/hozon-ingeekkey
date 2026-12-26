# 备份与提取教程（Mac / Windows）

目标：从**旧 iPhone** 上已经正常使用蓝牙钥匙的原版「哪吒汽车」App 数据中，导出接收版可导入的 `.ingeekkey` 备份。

> `.ingeekkey` 含密钥材料，请勿上传到网盘、GitHub、聊天群或发给他人。本工具只在本机读取备份，不发送任何网络请求。

## 0. 准备条件

- 旧 iPhone 上安装过原版哪吒汽车 App，并且该账号/车辆已经开通、激活蓝牙钥匙（原 App 里能看到并使用蓝牙钥匙）。
- 一台 Mac（macOS 12+）或 Windows 10/11 电脑，安装：
  - Mac：Finder 或 Apple Devices；Python 3.10+。
  - Windows：Apple Devices（Microsoft Store）或 iTunes（Apple 官网版）；Python 3.10+（python.org 安装包或 Microsoft Store 均可）。
- 足够存放整机备份的磁盘空间（建议至少为手机已用空间的 1.5 倍）和一根可靠的数据线。
- 记住一个**加密备份密码**：不是锁屏密码，是下面设置的本机备份密码；请记在安全的地方，忘记后无法解密备份。

## 1. 在旧 iPhone 上创建「加密本地备份」

### Mac（Finder / Apple Devices）

1. 用数据线把旧 iPhone 连到 Mac，解锁手机；如果手机弹出「要信任此电脑吗？」点「信任」并输入锁屏密码。
2. 打开 Finder（macOS 10.15+）或 Apple Devices，左侧选择你的 iPhone，进入「通用 / General」。
3. 选择「将 iPhone 上的所有数据备份到此 Mac」。
4. **勾选「加密本地备份」**（Encrypt local backup），按提示设置密码并确认。
5. 点击「立即备份」。保持数据线连接、手机解锁并停留在 Wi‑Fi 稳定的环境，等待备份完成。建议选择「不要备份到 iCloud」，确保数据在本机。
6. 备份完成后，在 Finder 的「管理备份」中右键该备份 →「在 Finder 中显示」，确认目录包含 `Manifest.plist`、`Manifest.db`、`Info.plist` 以及大量两位十六进制名称的文件夹。复制该目录路径，下一步使用。

> 不要把「加密本地备份」和「iCloud 备份」混淆：iCloud 备份无法用本脚本读取。加密本地备份密码与 Apple ID 密码无关。

### Windows（Apple Devices 或 iTunes）

1. 先安装 Apple Devices（Microsoft Store）或 Apple 官网版 iTunes，再用数据线连接旧 iPhone，解锁并点「信任」。
2. **Apple Devices**：打开后选择设备 →「通用 / General」→ 打开「将 iPhone 备份到此电脑 / Back up all of the data from your iPhone to this computer」；勾选「加密本地备份 / Encrypt local backup」，设置密码并确认 →「立即备份 / Back Up Now」。
3. **iTunes**（旧版界面）：打开设备 →「摘要 / Summary」→ 在「备份 / Backups」区域选择「将 iPhone 备份到此电脑」→ **勾选「加密本地备份」** →「立即备份」。
4. 等待完成。备份文件夹通常位于：
   - Apple Devices：`%USERPROFILE%\Apple\MobileSync\Backup\<设备UDID>`
   - iTunes：`%USERPROFILE%\AppData\Roaming\Apple Computer\MobileSync\Backup\<设备UDID>`（即 `%APPDATA%\Apple Computer\MobileSync\Backup`）
   - 如果不在这些位置：在资源管理器搜索 `Manifest.plist` 或 `Manifest.db`，定位到同时包含两者的文件夹。`<设备UDID>` 通常由 40 位十六进制字符（或带连字符）组成。

## 2. 安装 Python 依赖

在仓库根目录打开终端（Windows 用 PowerShell）：

### Mac / Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r tools/requirements.txt
```

### Windows PowerShell

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r tools/requirements.txt
```

> 若 PowerShell 禁止运行脚本，可执行 `Set-ExecutionPolicy -Scope Process Bypass` 后重试，或直接用 `.\.venv\Scripts\python.exe -m pip ...` 调用。

依赖仅两项：`iphone_backup_decrypt`（解密 iOS 13+ 加密备份）与 `pycryptodome`（AES）。

## 3. 运行提取工具

### Mac

```bash
python tools/extract_ingeekkey.py \
  --backup "$HOME/Library/Application Support/MobileSync/Backup/<设备UDID>" \
  --out "$HOME/Desktop/我的哪吒钥匙.ingeekkey"
```

### Windows PowerShell

```powershell
python tools\extract_ingeekkey.py `
  --backup "$env:USERPROFILE\Apple\MobileSync\Backup\<设备UDID>" `
  --out "$env:USERPROFILE\Desktop\我的哪吒钥匙.ingeekkey"
```

如果使用 iTunes 路径，把 `--backup` 换成：

```powershell
--backup "$env:APPDATA\Apple Computer\MobileSync\Backup\<设备UDID>"
```

运行后终端会提示：

```text
加密本地备份的密码:
```

输入第 1 步设置的备份密码（输入时不回显），等待解密。成功时类似：

```text
提取成功：已生成哪吒钥匙备份（含密钥，请妥善保管，不要上传或发给他人）。
  VIN: L U Z A…5268  车型: EP12  BLE ID: D7B6…576D
  TA 文件大小: key=390 info=147 edf=70 字节；Keychain 钥匙项: 28 字节
  输出: .../我的哪吒钥匙.ingeekkey  (约 1600 字节, SHA-256 ...)
```

工具只打印脱敏的 VIN / BLE ID，不会把密钥打印到屏幕；输出文件在 macOS/Linux 上权限为 `0600`。

### 自动化 / 非交互终端（可选）

若你在脚本中调用，可用 `--password-stdin` 从标准输入传入密码，避免把密码放在命令行参数里（命令行参数可能进入 shell 历史）：

```bash
printf '%s\n' "$BACKUP_PASSWORD" | python tools/extract_ingeekkey.py --password-stdin --backup "..." --out "..."
```

注意：`printf` 或环境变量仍可能被 shell 历史/进程环境记录；普通用户建议交互式输入。

### 参数说明

| 参数 | 说明 |
| --- | --- |
| `--backup PATH` | 必填。包含 `Manifest.plist`、`Manifest.db` 的加密本地备份目录 |
| `--out PATH` | 必填。输出 `.ingeekkey` 文件路径 |
| `--service SERVICE` | 可选。备份里有多套 TA 时指定完整 service（正常只有一个钥匙不需要） |
| `--password-stdin` | 可选。从标准输入读备份密码（非交互使用） |
| `--force` | 可选。覆盖已存在的输出文件 |

## 4. 传到新 iPhone 并在接收版导入

1. 将 `.ingeekkey` 通过 AirDrop、iCloud Drive/「文件」App、数据线等方式传到新 iPhone。**避免通过公共聊天/邮件/第三方网盘传输。**
2. 用普通 Apple 证书签名并安装 `releases/哪吒钥匙-1.0.12.ipa`（详见 [接收版说明](INGEEK-RECEIVER.md)）。
3. 打开「哪吒钥匙」→ 右上角齿轮 →「设置」→「导入钥匙」，在文件选择器选中 `.ingeekkey`。
4. 导入成功后 App 会保存到本机 `Documents/IngeekKey/` 与自身 Keychain，并自动初始化连接车辆。
5. 若系统弹出「蓝牙配对请求」，读取 App 顶部蓝色大字 **「蓝牙配对码：XXXXXX」**，输入后点系统「配对」。
6. 若此前已经用另一套钥匙初始化过，App 会提示退出并重新打开后再连接。
7. 确认连接、解锁正常后，建议删除新手机和旧电脑上的 `.ingeekkey` 临时副本，并清理「文件」App 的最近删除/下载目录。

## 常见问题

| 现象 / 报错 | 原因与处理 |
| --- | --- |
| `该本地备份未加密...` | 备份时没勾选「加密本地备份」。重新按第 1 步勾选并完整备份一次；未加密备份无法读取 Keychain |
| `无法解锁备份：请确认密码正确且备份完整` | 密码错误，或复制备份目录时漏文件/未等备份完成。确认密码；检查目录中有 `Manifest.plist`、`Manifest.db` 和大量两位字符文件夹 |
| `备份中找不到哪吒汽车 App 的偏好设置` | 这台手机没有安装/登录原 App，或备份不包含 App 数据；确认用的是旧手机且备份完整。仍可在旧手机用「哪吒提取钥匙」直接导出 |
| `备份中没有找到完整的 Documents/ta/... 三件套` | 原 App 尚未激活蓝牙钥匙，或 TA 文件被 App 排除在备份之外。先在原 App 确认钥匙可用；必要时用「哪吒提取钥匙」在原手机直接导出 |
| `备份的 keychain 中没有找到该钥匙的 INGEEK 通用密码项` | 该项可能受 `ThisDeviceOnly` 保护未进入备份，或 Keychain 数据缺失。可在旧手机用「哪吒提取钥匙」导出，或重新做加密本地备份 |
| `缺少依赖 iphone_backup_decrypt` | 没有激活虚拟环境或没安装依赖：重新执行 `pip install -r tools/requirements.txt` |
| 提取成功但接收版提示「备份文件校验失败」 | 文件传输中损坏/被编辑；重新提取并核对 SHA-256。不要手工修改 JSON |

## 原理与安全边界

- 本工具用 `iphone_backup_decrypt` 解开备份的 `Manifest.db` 与加密文件，读取 `AppDomain-com.hozon.sales.app` 下的偏好设置、`Documents/ta/<service>_{key,info,edf}`，以及 `KeychainDomain/keychain-backup.plist`。
- Keychain 的 `genp` 项采用 Apple 备份密钥库保护：`v_Data` 头部是 `version=3 / class / wrapped-key / AES-GCM 密文`。脚本按公开的 irestore 算法解包 class key，并以空 IV AES-GCM 验证、解密，再用最小 DER 解析器取出 `v_Data` 密钥字段。
- `.ingeekkey` 格式与接收版兼容：`format=com.hozon.ingeekkey.backup`、`version=1`，body 含 `profile`、`ta`（key/info/edf Base64）、`keychain`；`sha256` 对 canonical JSON（排序键、无空格、`/` 转义为 `\/`，与 Apple Foundation 一致）计算，仅防损坏，不提供保密。
- 没有真实的加密备份样本时，脚本用合成 DER / keybag / AES-GCM / KeyWrap 夹具做单元测试，并把生成的备份交给 iOS App 同款 `IngeekKeyBackup` 解码器交叉验证；**真实备份端到端仍可能因 iOS 版本/原 App 更新而变化**。若失败请保留完整错误信息（不要附带密钥或原始备份）再排查。
