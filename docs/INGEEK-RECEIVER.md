# 哪吒钥匙（接收版）1.0.5 使用说明

## 这是什么

「哪吒钥匙」是普通 Apple 证书签名版 iPhone 使用的接收端：**导入另一台设备上「哪吒提取钥匙」导出的 `.ingeekkey`，在本机保存钥匙并连接车辆。**

- 显示名称：哪吒钥匙
- Bundle ID：`com.hozon.ingeekkey.receiver`
- 版本：1.0.5（build 6）
- 可执行文件：`IngeekKeyReceiver`
- 安装包：`releases/哪吒钥匙-1.0.5.ipa`（约 7.7 MB）
- 不需要 TrollStore/越狱；不要求新手机安装原哪吒汽车 App；不需要原账号在新手机登录。
- IPA **不含任何个人钥匙材料**；ad-hoc 签名仅用于结构验证，安装前必须用你自己的普通 Apple 证书重签。

## 使用流程

1. 在已安装「哪吒提取钥匙」（TrollStore/越狱版）的旧设备上：右上角齿轮 →「设置」→「导出钥匙」，保存生成的 `IngeekKey-<VIN>-<时间>.ingeekkey`。或者按 [备份与提取教程](BACKUP-AND-EXTRACT.md) 从旧 iPhone 加密本地备份生成 `.ingeekkey`。
2. 用普通 Apple 证书签名并安装本 IPA（见下一节）。
3. 打开 App，允许蓝牙和定位权限。首次没有钥匙时顶部会提示「请先导入钥匙备份」。
4. 右上角齿轮 →「设置」→「导入钥匙」，选择 `.ingeekkey`。
5. 导入成功后 App 自动保存并初始化，开始连接车辆。系统出现蓝牙配对请求时，看 App 顶部蓝色大字「蓝牙配对码：XXXXXX」，手动输入并点系统「配对」。
6. 连接成功后中央锁圆钮显示当前锁状态；点按即可在解锁/闭锁之间直接切换（不再弹选择框）。四门与尾门圆钮显示车辆上报的开/关状态；前舱盖字段不被车辆上报，已从界面移除。
7. 如果之前已成功初始化过旧钥匙，导入会提示「导入成功，请重新打开 App」。完全划掉 App 再打开即可加载新钥匙。

> 接收版只导入，不导出，也不会自动扫描原哪吒汽车 App。换机前请在旧设备保留一份可用备份；`.ingeekkey` 含密钥，导入完成后可删除。

## 设置菜单

右上角齿轮进入「设置」页：

- **蓝牙钥匙 → 导入钥匙**：选择 `.ingeekkey` 恢复配对材料。
- **应用 → 使用说明**：查看基本操作、蓝牙配对步骤、日常使用与安全提示；页面底部附项目主页与教程链接（`https://github.com/willc-x/hozon-ingeekkey`）。
- **应用 → 应用日志**：查看、复制钥匙、蓝牙、配对码与车辆指令日志（不记录密钥内容）。

接收版没有「导出钥匙」按钮，避免误解为可反向导出。

## 普通签名说明

本 IPA 是 ad-hoc 签名且**不含任何自定义 entitlements**，不能直接安装。请使用 Xcode、Sideloadly、AltStore/SideStore、Signulous 或其他普通签名工具，用你自己的 Apple 证书与对应 provisioning profile 重签整个 IPA（含 `Frameworks/IngeekDK.framework` 与 `Frameworks/Ares.framework`）。

关键要求：

- App ID / Bundle ID 使用 `com.hozon.ingeekkey.receiver`（或你团队内可用的显式 App ID，同时修改 `Info.plist` 的 `CFBundleIdentifier`；代码没有固定 Bundle ID）。
- 签名 entitlements 应来自你的 provisioning profile：包含 `application-identifier`（`你的TeamID.com.hozon.ingeekkey.receiver`）与你的 Keychain 默认访问组（一般 Xcode 自动处理；手工签名可包含 `keychain-access-groups = [你的TeamID.com.hozon.ingeekkey.receiver]`）。
- **不要**加入 `platform-application`、`com.apple.private.MobileContainerManager.allowed`、`com.apple.private.security.storage.AppDataContainers`、原团队 `com.hozon.sales.app` 的 Keychain 组、`no-sandbox` 或容器绝对路径读取权限。接收版不使用这些权限，也没有相关代码。
- 如果安装后写入 Keychain 返回 `-34018`，通常是重签没有带上你自己的 `application-identifier` / Keychain 访问组，或使用了不支持 Keychain 的临时签名，不是备份文件损坏。
- 蓝牙、后台蓝牙、定位、运动权限说明已保留在 Info.plist；首次启动请允许蓝牙与定位权限。

## 版本说明

### 1.0.5

- 设置页新增「使用说明」菜单：点击后进入帮助页，说明导入钥匙、蓝牙配对、日常使用与安全提示；描述文本最底部展示项目主页与教程链接 `https://github.com/willc-x/hozon-ingeekkey`。
- 功能与 1.0.4 相同：顶部常驻配对码、只导入备份、无私有 entitlements。

### 1.0.4

- 主界面左上角标题由「哪吒汽车」改为「蓝牙钥匙」，字号 30pt → 28pt 粗体。
- 功能与 1.0.3 相同：顶部常驻配对码、只导入备份、无私有 entitlements。

### 1.0.3

- 桌面显示名称由「哪吒钥匙接收版」改为「哪吒钥匙」，Bundle ID 不变。
- 设置页底部提示同步为「仅支持导入由哪吒提取钥匙导出的 .ingeekkey 备份」。

### 1.0.2（真机验证）

- 修复配对码显示时机：此前用 `UIAlertController` 显示配对码，系统「蓝牙配对请求」弹窗会压住它，等系统弹窗消失后应用弹窗才出现，无法边看边输入。
- 改为在标题下方状态行常驻显示 20pt 等宽粗体蓝色「蓝牙配对码：XXXXXX」，系统配对弹窗出现时仍可见；去掉无用的「复制配对码」弹窗。
- 连接成功、用户取消/重新连接时清除旧码；SDK 重连状态回调不会覆盖正在显示的配对码；配对码仅来自本次 SDK 回调，不硬编码、不持久化。
- 已在普通签名真机上验证：系统弹窗期间能看到顶部配对码，手动输入后配对并连接成功。

### 1.0.1

- 同时实现 SDK 实际转发的 `didReceivePairCode:code:` 与三参数 `didReceivePairCode:vin:pairCode:` 回调；此前只实现三参数版导致配对码回调丢失。
- 固定/自动/接收版均已同步修复。

### 1.0.0

- 从自动版拆出普通签名专用接收版：删除原 App 容器扫描、原团队 Keychain 组、私有 entitlements；只导入 `.ingeekkey`。

## 与自动提取版的区别

| | 哪吒钥匙（接收版） | 哪吒提取钥匙（自动版） |
| --- | --- | --- |
| 安装 | 普通 Apple 证书重签，无 TrollStore 也可 | 需 TrollStore/越狱及私有 entitlements |
| 钥匙来源 | 导入 `.ingeekkey`（自动版导出或本仓库提取脚本生成） | 首次从原哪吒 App 容器与 Keychain 提取，之后本机保存 |
| 原 App 依赖 | 无 | 仅首次提取需要 |
| Keychain | 本 App 默认访问组 | 原团队组 + 自动版自有组 |
| 导出 | 无 | 设置页可导出 `.ingeekkey` |

## 验证情况与限制

- 1.0.5 IPA 已解包验证：`codesign --verify --deep --strict` 通过；Info.plist 版本 1.0.5 (6)、Bundle ID、显示名、可执行文件名正确；二进制包含顶部配对码显示逻辑（`activePairCode`、`renderPairingCodeInHeader`、`didReceivePairCode:code:`、`didReceivePairCode:vin:pairCode:`）以及使用说明页（`GuideViewController`、`onGuide`、`receiverMode`）；IPA 内无 TA 文件、`profile.json` 或 `.ingeekkey` 备份。
- 1.0.2 顶部常驻配对码显示已在用户的普通签名真机上验证；1.0.3 为改名，1.0.4 为标题调整，1.0.5 仅新增使用说明页，未重新进行真机回归。
- 新手机仍需与车端完成一次蓝牙配对（配对码来自本次 SDK 回调）；原手机已配对关系不会随备份迁移。
- 备份迁移依赖原车钥匙材料仍有效且车端允许该钥匙使用；若原厂撤销、钥匙过期或车辆限制，App 无法绕过。
