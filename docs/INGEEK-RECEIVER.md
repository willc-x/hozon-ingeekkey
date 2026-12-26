# IngeekKeyReceiver 1.0.14 — 普通签名用的「哪吒钥匙」

## 用途

这个版本只做两件事：**导入另一台设备上「哪吒提取钥匙 1.4.1 及以上（1.4.2 / 1.4.3 / 1.4.4 / 1.4.5 / 1.4.6 / 1.4.7 / 1.4.8 / 1.4.9 / 1.4.10 / 1.4.11 / 1.4.12 / 1.4.13 / 1.4.14 / 1.4.15）」导出的 `.ingeekkey` 备份，然后在本机使用其中的钥匙连接车辆**。适合用普通 Apple 证书签名安装的新手机，不需要越狱/TrollStore，也不要求新手机上存在原哪吒汽车 App。

- 显示名称：哪吒钥匙
- Bundle ID：`com.hozon.ingeekkey.receiver`
- 版本：1.0.14 (build 15)
- 可执行文件：`IngeekKeyReceiver`
- 本地产物：`releases/哪吒钥匙-1.0.14.ipa`（7,722,962 字节）
- SHA-256：`7d2cd7adf3451354b51721d5c71d698b26d5d5d4e22b8fe5619191bc7dc7b44a`

## 1.0.14 连接速度优化

- 为缩短打开 App 后连接车辆的等待时间：`viewDidLoad` 立即调用 `[[IngeekKeyManager shared] start]`（原延迟 0.15 秒）；SDK 初始化成功后 0.05 秒即调用 `connectVehicle`（原 0.6 秒）；`attemptConnect` 直接调用 `connectVehicleWithProperty:`，移除原先 0.15 秒主队列延迟；扫描未连接自动重试由 15 秒缩短为 8 秒。
- 连接看门狗周期由 2 秒缩短为 1 秒，同时保留「连续两次 Down」判定；失联后重连等待 1.5 秒→0.5 秒，连接失败重试 5 秒→1.5 秒，SDK 断开回调后的重连等待 2 秒→0.8 秒，前台恢复强制重试最小间隔 3 秒→1 秒。
- 车辆状态就绪门控、蓝牙断连自愈、锁/尾门乐观更新、尾门开启、图标与使用说明均保持不变。仅调整 App 侧时序，不修改 SDK 内部扫描或认证逻辑；已通过编译、ad-hoc 签名、Info/符号校验，尚未真机回归，请重点观察快速重试下连接是否稳定。

## 1.0.13 车辆状态就绪门控（历史）

- 修复 1.0.12 打开后顶部先显示「已连接」、车辆图标仍为问号数秒才正常的问题：BLE 链路刚连通（`didConnectToVehicle` 或看门狗对账发现链路 Up）但尚未收到车辆状态上报时，管理器新增的 `vehicleStatusReady` 仍为 NO，顶部状态改为「正在获取车辆状态…」（蓝色脉冲）。
- 收到首个非空 `didReceiveVehicleInfo:` 车辆状态上报后置 `vehicleStatusReady=YES`，顶部立即切换为「已连接」（绿色），同时车辆图标显示真实状态。命令反馈 1.8 秒后的状态回退同样遵守该门控；重新连接、取消、断开、连接失效、连接失败与导入备份时重置为 NO。
- 其余功能与 1.0.12 相同（含尾门圆钮开启后备箱、蓝牙图标资源拆分、蓝牙断连自愈、锁图标乐观更新、浅色徽标修复、顶部常驻配对码与使用说明入口）。仅涉及界面状态文案门控，不改变 BLE 连接、配对、命令发送与 SDK 调用逻辑。

## 1.0.12 尾门按钮开启后备箱

- 车尾中央的尾门圆钮由只读状态改为可点击按钮：已连接且车辆未上报尾门开启时，点按发送开启后备箱指令（`command=3`、`tag=9`、`timeout=10.0s`，参数来自原 App `IngeekDK.bundle/ingeek_config` 中 EP12 的「电动尾门控制-开启」）。
- 点击后尾门圆钮立即显示橙色「…」等待车端确认；车端上报 `trunk` 为开启后清除标记并确认。命令发送失败、SDK 指令失败、12 秒超时未确认或断开连接时，恢复为车辆上报状态；待确认期间忽略重复点击；车辆已上报开启时不再重复发送开启指令。
- 四扇车门圆钮仍为只读状态；未连接时尾门圆钮禁用。使用说明同步补充「点按尾门圆钮可开启后备箱」。
- 其余功能与 1.0.11 相同（含蓝牙图标资源拆分、蓝牙断连自愈、锁图标乐观更新、浅色徽标修复、顶部常驻配对码与使用说明入口）。该功能已在接收版 1.0.12 上真机验证可单独开启尾门（2026-12-26），提取版 1.4.15 沿用同一实现。

## 1.0.11 顶部与底部蓝牙图标拆分

- 修复 1.0.10 顶部状态行的蓝牙图标变细的问题：之前顶部与右下角按钮共用同一张 `Artwork/bluetooth.png`，将按钮描边改为 3/64 时顶部也随之变细。
- 顶部状态行改用独立资源 `Artwork/bluetooth_header.png`（6/64 描边，16×16pt 显示，圆角端点/连接，与 14pt 状态文字笔画协调）；右下角蓝牙按钮继续使用 `Artwork/bluetooth.png`（3/64 标准描边，与其他操作图标一致）。
- 其余功能与 1.0.10 相同（含蓝牙断连自愈、锁图标乐观更新、浅色徽标修复、顶部常驻配对码与使用说明入口）。

## 1.0.10 共享蓝牙图标描边恢复标准粗细（历史）

- 当时共享的蓝牙图标描边由 6/64 恢复为与其他图标一致的 3/64，保留 16×16 尺寸、圆角端点/连接与品牌蓝配色；该共享素材同时用于顶部状态行，导致顶部图标也变细，已在 1.0.11 拆分修复。
- 其余功能与 1.0.9 相同（含蓝牙断连自愈、锁图标乐观更新、浅色徽标修复、顶部常驻配对码与使用说明入口）。

## 1.0.9 顶部状态行图标优化（历史）

- 主界面「蓝牙钥匙」下方去掉钥匙图标，只保留蓝牙图标与连接状态文字。
- 蓝牙图标由 14×14 调整为 16×16，视觉高度与 14pt 状态文字一致；颜色仍固定为品牌蓝。1.0.9 曾将共享素材加粗为 6/64，1.0.10 将其改回 3/64（顶部也随之变细）；1.0.11 已拆分为顶部 6/64 与底部 3/64 两张资源。
- 其余功能与 1.0.8 相同（含蓝牙断连自愈、锁图标乐观更新、浅色徽标修复、顶部常驻配对码与使用说明入口）。

## 1.0.8 蓝牙断连自愈

- 修复 BLE 链路实际断开但 SDK 未回调时，界面仍停在「已连接」、再点连接也没有反应的问题。
- 应用每 2 秒探测一次真实 BLE 链路状态（同时检查车辆连接状态与 BLE 适配器连接状态）；连续两次确认已断开，或应用回到前台时发现已断开，会立即清除旧的已连接状态、刷新界面为未连接、清理 SDK 旧连接，并在 1.5 秒后自动重连。
- 重连中若探测到 SDK 已连接，会恢复为已连接；回到前台时若仍在等待连接且距上次尝试已超过 3 秒，会立即重试一次。
- 其余功能与 1.0.7 相同（含锁图标乐观更新、浅色徽标修复、顶部常驻配对码与使用说明入口）。

## 1.0.7 锁图标乐观更新

- 点击中央门锁后先立即切换到目标图标（解锁为蓝色开锁，闭锁为黑色闭锁），图标略透明并显示橙色「…」徽标；等待车端上报 `doorLock` 等于目标状态后清除标记并确认。
- 命令发送失败、SDK 指令失败或 5 秒内未收到车端确认时，回退到最近一次车辆上报状态；待确认期间忽略重复点击，断开连接时清除待确认状态。
- 使用说明同步补充上述行为。其余功能与 1.0.6 相同（含浅色模式徽标修复、顶部常驻配对码、使用说明入口）。

## 1.0.6 圆形边框绘制修复

- 修复浅色模式下所有圆形图标右上角的小问号徽标、蓝色/绿色状态点被图标白色描边压住的问题：将圆形边框从 `layer.borderWidth` 改为位于图标/徽标下方的独立 `CAShapeLayer`，边框仍为 1pt 浅色白边/深色细边，阴影、圆角、点击动画不变。
- 其余功能与 1.0.5 相同。

## 1.0.5 使用说明入口

- 设置页新增「使用说明」菜单：点进去展示基本操作、蓝牙配对、日常使用与安全提示。
- 使用说明的描述文本最底部展示 GitHub 项目主页：`https://github.com/willc-x/hozon-ingeekkey`。
- 功能与 1.0.4 相同：顶部常驻配对码、只导入备份、无私有 entitlements、普通证书重签。

## 1.0.4 标题调整

- 主界面左上角标题由「哪吒汽车」改为「蓝牙钥匙」，字号由 30pt 调为 28pt 粗体。
- 功能与 1.0.3 相同：顶部常驻配对码、只导入备份、无私有 entitlements、普通证书重签。

## 1.0.3 名称调整

- 手机桌面显示名称由「哪吒钥匙接收版」改为「哪吒钥匙」；Bundle ID 仍为 `com.hozon.ingeekkey.receiver`。
- 设置页底部提示同步改为「仅支持导入由哪吒提取钥匙导出的 .ingeekkey 备份」。
- 功能与 1.0.2 相同：顶部常驻配对码、只导入备份、无私有 entitlements、普通证书重签。

## 与自动提取版 1.4.x 的区别

1. **不再扫描原哪吒汽车 App**：移除了 MCM / LSApplicationProxy 容器定位、原 App 偏好解析、TA 文件自动复制、Keychain 原访问组读取与复制等全部代码；接收版没有 `com.hozon.sales.app`、原团队 ID、原 Keychain 组或原偏好字段的硬编码。
2. **不再使用固定 Keychain 访问组**：所有 Keychain 查询/新增/更新不设置 `kSecAttrAccessGroup`，使用**本 App 自己的默认访问组**。默认访问组由正常签名时的 `application-identifier` 决定，因此不会固定到 `YKX9TJ8BPZ.*`，也不会读取/修改原 App 或自动版的 Keychain 项。
3. **不再携带私有权限**：IPA 内没有任何 private entitlements、`platform-application`、`no-sandbox`、容器读取异常或固定 `keychain-access-groups`；本机构建只做 ad-hoc 签名用于校验，正式分发时由普通证书签名工具重新签名。
4. **只读本机数据**：启动时只读取本应用自己的 `Documents/IngeekKey/profile.json`、`Documents/ta/<service>_key|info|edf` 与默认 Keychain。缺少任意一项时不会自动提取，也不会联网申请新钥匙，只显示「请先导入钥匙备份」。
5. **只有导入入口**：右上角齿轮 → 设置 中保留「导入钥匙」「使用说明」和「应用日志」，导出入口及导出回调已从接收版源码移除，避免误以为接收版也能导出。备份格式与校验代码沿用自动版，不修改 `.ingeekkey` 格式。

## 1.0.1 配对码修复

1.4.1/1.0.0 只实现了 `didReceivePairCode:vin:pairCode:`，但 IngeekDK 的内部转发会先检查 `connectDelegate` 是否实现 **`didReceivePairCode:code:`**，未实现时配对码回调会被丢弃。因此接收版虽然导入了钥匙，配对阶段仍可能只看到系统弹窗而看不到配对码，看起来像是“配对码只显示在原版哪吒汽车 App 里”。原版哪吒 App 的 `HZPepsControl` 正好实现了 `didReceivePairCode:code:`。

1.0.1 同时实现 `didReceivePairCode:code:` 与 `didReceivePairCode:vin:pairCode:`，二者都转到同一个配对码处理逻辑并显示应用内「蓝牙配对」弹窗（含配对码、复制按钮），并做 1.5 秒内相同配对码去重。固定版/自动版也同步修复并更新为 1.4.2。

## 1.0.2 顶部常驻显示配对码

1.0.1 在普通签名新手机上已验证能收到配对码回调，但显示方式仍有问题：系统会先显示自己的「蓝牙配对请求」并等待输入，应用此时再调用 `presentViewController:` 弹 UIAlertController 会被系统排队，直到系统弹窗消失才出现；此时弹出一个带「复制配对码」的弹窗已经没有意义，因为用户需要的是在系统弹窗还在的时候看到 6 位码。

1.0.2 的改动：

- **不再弹应用配对码对话框**：`pairCodeHandler` → `showPairingPromptWithVIN:code:` 直接调用顶部显示逻辑，不再创建 UIAlertController、不再提供「复制配对码」按钮。
- **直接绘制顶部状态行**：在「蓝牙钥匙」标题下方、蓝牙/钥匙图标后，把状态文字换成 20pt 等宽粗体蓝色「蓝牙配对码：XXXXXX」（`adjustsFontSizeToFitWidth` 防止窄屏截断）。该标签属于应用根视图，位于系统配对弹窗上方，系统弹窗出现时仍可直接读数并手动输入。
- **不被连接状态覆盖**：只要 SDK 仍处于 `connecting`，后续「正在连接/自动重试」回调不会冲掉配对码；连接成功（`connected=YES`）时恢复普通状态字体并显示已连接；用户点击连接圆钮取消/断开/重新连接时清除旧配对码；下一次配对回调会立即刷新为新码。
- **来源不变**：配对码只来自本机导入的钥匙在本轮 BLE 配对时 SDK 的 `didReceivePairCode:code:` / `didReceivePairCode:vin:pairCode:` 回调，不硬编码、不联网获取、不保存到磁盘；同码 1.5 秒内去重。

固定版/自动版也在 1.4.3 同步改为顶部显示配对码；旧 1.4.2 及以前版本仍在 GitHub 历史中保留。

## 使用流程

1. 在已安装并正常使用「哪吒提取钥匙 1.4.1」的设备上，打开右上角齿轮 → 设置 →「导出钥匙」，把生成的 `IngeekKey-<VIN>-<时间>.ingeekkey` 保存到「文件」或通过 AirDrop/数据线传到新手机。
2. 用普通 Apple 证书签名并安装本 IPA（见下一节）。接收版 Bundle ID 与自动版不同，可与自动版同时安装，导入不会覆盖自动版的数据。
3. 首次打开，点右上角齿轮 →「导入钥匙」，在系统文件选择器中选择 `.ingeekkey` 备份。导入后应用自动初始化并连接车辆；系统弹出「蓝牙配对请求」时，直接读取应用顶部蓝色「蓝牙配对码：XXXXXX」并输入，再点系统弹窗的「配对」。
4. 导入完成时：
   - 若当前会话尚未初始化过 SDK：自动开始用新钥匙初始化并连接车辆；
   - 若之前已成功初始化过旧钥匙：会提示先完全退出并重新打开 App 再连接（SDK 初始化后不会热切换钥匙）。
5. 之后每次启动直接读取本机保存的钥匙，不再需要原哪吒 App 或备份文件。

## 普通签名说明

本 IPA 内的 ad-hoc 签名（不含任何自定义 entitlements）只用于验证包结构，**不能直接用普通 Apple 证书安装，也不应把旧项目的 entitlements 文件套到接收版上**。请使用 Xcode、AltStore/SideStore、Sideloadly、Signulous 或其他普通签名工具，用你的 Apple 证书和对应 provisioning profile 重新签名整个 IPA（含 `Frameworks/IngeekDK.framework`、`Frameworks/Ares.framework`）。

关键要求：

- App ID / Bundle ID 使用 `com.hozon.ingeekkey.receiver`（或你团队内可用的显式 App ID，同时修改 `Info.plist` 的 `CFBundleIdentifier`；代码中没有固定 Bundle ID）。
- 签名后的 entitlements 应来自你的 provisioning profile：包含你的 `application-identifier`（`TEAMID.com.hozon.ingeekkey.receiver`），以及 Keychain 默认访问组（一般由 Xcode 自动生成；若手工签名，可加入 `keychain-access-groups = [TEAMID.com.hozon.ingeekkey.receiver]`）。
- 保留 `get-task-allow` 按你的开发/分发证书配置，不要手工加入原团队 ID、`com.hozon.sales.app` 或任何私有权限。
- 蓝牙、后台蓝牙、定位、运动权限说明已保留在 Info.plist；首次启动请允许蓝牙与定位权限。
- 如普通签名后 Keychain 写入返回 `-34018`，通常是重签名没有带上你自己的 `application-identifier` / Keychain 访问组，或使用了不支持 Keychain 的临时签名，不是钥匙文件损坏。

## 验证情况

- 尾门开启 `command=3/tag=9/timeout=10` 来自原 SDK 配置；接收版 1.0.12 已于 2026-12-26 真机验证可单独开启尾门，提取版 1.4.15 沿用同一实现。
- 接收版 1.0.14 源码编译链接通过；`releases/哪吒钥匙-1.0.14.ipa` 解包后 `codesign --verify --deep --strict` 通过，Info.plist 字段与上述一致；二进制包含 `didReceivePairCode:code:`、`didReceivePairCode:vin:pairCode:`、顶部配对码显示逻辑（`activePairCode`、`renderPairingCodeInHeader`）、使用说明页（`GuideViewController`、`onGuide`、`receiverMode`）、锁图标乐观更新逻辑、尾门开启逻辑（`sendTrunkOpen`、`vehicleViewDidTapTrunkControl:`、`beginTrunkTransitionWithTimeout:`）与连接看门狗（`startConnectionWatchdog`、`connectionWatchdogTick`、`reconcileConnectionStateForce:`、`handleConnectionLostWithReason:`），以及车辆状态就绪门控（`vehicleStatusReady`、状态文案「正在获取车辆状态…」/「车辆链路已连接，正在获取车辆状态…」/「已收到车辆状态，界面切换为已连接」），主界面标题为「蓝牙钥匙」。1.0.14 尚未重新真机回归（新增的连接速度优化需重点确认快速重试下连接是否稳定）。顶部状态行已移除 `keyIconView`，保留 16×16 的 `bluetoothIconView`，顶部状态行加载 `Artwork/bluetooth_header.png`（6/64 描边，SHA-256 `c7c67e8ac1da2eb52749bd5972dbf2f3d4f73738698974fc08223c0e811f8f8c`），右下角按钮加载 `Artwork/bluetooth.png`（3/64 标准描边，SHA-256 `335c2339913c77c811743ab218b25fde0d8159eb82ed1a6bb31e5e817dbc0c4d`），两张资源在包内均已确认存在。
- IPA 中没有 TA 文件、`profile.json` 或 `.ingeekkey` 备份；`IngeekDK.bundle` 中的配置与空白 keystore 属于 SDK 运行资源。
- 主机侧对接收版 `IngeekKeyBackup` 做了往返测试：编码/解码一致，篡改后 SHA-256 校验拒绝。
- 1.0.1 的配对码回调已在用户的普通签名真机上验证（截图显示系统弹窗消失后出现带码弹窗）。
- 1.0.2 顶部常驻配对码已在用户的普通签名真机上验证：系统蓝牙配对弹窗出现期间顶部能直接看到配对码，手动输入后配对并连接成功（用户 2026-12-17 反馈确认）。
