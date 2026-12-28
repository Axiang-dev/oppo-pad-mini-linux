# OPPO Pad Mini 对齐 ArmadaOS 上游的维护计划

这份文档是下一次接着做的入口。先读[当前状态](status.md)、[实测记录](experiments.md)和[构建锁](../armada/opd2515-build.lock.json)。只在 `port/opd2515-armada-alignment` 维护这轮工作。它从 `test/opd2515-maint2` 的 [21fee2f](https://github.com/Axiang-dev/oppo-pad-mini-linux/commit/21fee2fc1ba53ac555f54226f29c2201865892cc) 分出。原测试分支留作对照。主线和公开的 Preview 2 保持原状。将来是否合并、是否另发镜像由维护者另行决定。

## 还没完成的工作

平板已从 #195 直接升到 #197，随后安装 [#198 显示对照版](experiments.md#native-test-198)。#197 和 #198 进入桌面时均有白条和闪烁。#198 恢复了 #195 的显示输出代码，问题仍在。给 KWin 单独加载修正版 Mesa 并重启图形桌面后，渲染器从 llvmpipe 变为 Adreno 829，机主确认画面和触控正常。此次同时改变了画面缓冲区布局，白条的具体成因仍需区分。临时挂载方案同时导致 X11 套接字创建失败，未纳入启动流程。独立 EFI 直启版仍待核对固件内存布局。

| 范围 | 已有证据 | 还缺什么 |
| --- | --- | --- |
| 直接引导 | 官方菜单曾转交本地加载器启动。独立的 [EFI Stub 版](experiments.md#native-test-197)已编译和离线组装 | 确认固件实际内存表、保留区、无线固件传递及进入桌面。日用入口仍使用原加载器 |
| 电源和显示 | #198 硬件渲染下锁屏再亮屏出现一次彩色噪点，再次熄屏点亮恢复。整机睡眠计数为零。#195 手动切省电和均衡有效。在 #197 和 #198 开机后，TuneD 未覆盖均衡档的 CPU 策略 | 验证整机重启后的 KWin 渲染器、游戏负载和唤醒后 GPU 档位。唤醒花屏、亮一下又熄灭、桌面选框残留仍未确认根治 |
| 游戏、触控和驱动 | #194 的 Devel 驱动已实测《Alien Swarm》。WinNative 能枚举 GPU。代码已有按游戏选择、触控恢复和桌面默认值修正 | 镜像里的 Stable 26.2.6 不识别 Adreno 829，现有逻辑跳过它。需实测跨游戏切换和桌面与 Gamescope 往返，确认触摸和手柄都能操作 |
| 应用与声音 | 已取消覆盖整个 /usr。系统 RPM 文件保持原样，#198 实测扬声器有声，另有延迟声卡注册等待和上游 AudioReach 休眠处理 | 新版安装软件、更新 Mesa、重启后启动应用，再确认开机和唤醒都有声音。录音、外接音频切换尚未验收 |
| 无线与 USB | #198 已连 Wi-Fi，蓝牙鼠标和桌面拖框松手正常。历史版本验证了三种手柄模式。蓝牙初始化增加控制器变化检查 | 新版分开开关两种无线、反复睡眠、带集线器冷启及多次热插拔。手柄端口读取重试按要求暂缓 |
| 安装和更新 | 开发分支可在一次工作流内配套生成启动文件、分段镜像和 Agent，已做本地模拟及 [#195 到 #197 的离线回退演练](opd2515-offline-update.zh-CN.md) | 整条云构建、全新安装首启扩容、保留应用和游戏的升级回退还要验证。未切换公开版本 |

仍有长期工作，包括核对[正式 Linux 7.4 静态对照](opd2515-kernel-delta.zh-CN.md)后剩下的高通依赖、长待机耗电和快充。目前没有把单系统安装、自动改分区表或 NPU 加速列为这次合并测试的通过条件。

## 后续任务 · 一键安装技能

等本轮 P0–P3 适配稳定后，为使用同款 OPPO Pad Mini（OPD2515）的普通用户制作 Agent 一键安装 skill。复用现有安装 Agent，让用户用一句话启动机型检查、配套文件准备和安装引导。写入前用简明中文列出将覆盖的内容及保留的数据，取得明确确认。现阶段仅记录需求。

## 想做到什么

用户从 BDS 启动，能直接进入可触控的桌面、打开预装的 Steam、接手柄玩游戏。重启后应用和游戏仍在，拔插和睡眠不需要手动修驱动。尽量用 ArmadaOS 原有的设备配置、游戏启动、桌面和服务。每一项本地改动都要说清适用范围、为什么需要、什么时候能删。

| 层次 | 沿用的部分 | OPD2515 需要保留或补齐的部分 |
| --- | --- | --- |
| 启动和安装 | 沿用上游 ARM64 系统内容和构建来源 | 支持机型的 [OpenABL 安装流程](https://armadaos.dev/getting-started/flashing-to-an-sd-card/) 不能照搬。保留 ColorOS、GBL 的 BDS 菜单、独立 EFI、内核、DTB、早期根文件系统、armada-root。保留 EFI 启动器读取的无线固件，清理依据必须包括间接引用。 |
| 设备识别 | 上游 [device-env](https://github.com/armada-os/armada/blob/dfed5d61e344c473c6e3c654f4090d7f618f3a5a/system_files/usr/libexec/armada/device-env) 读取设备树型号，再读机型配置 | 精确匹配 `OPPO Pad Mini OPD2515`。SoC 是 SM8845。不能借用 SM8750 身份、频率、供电、充电或散热参数。 |
| 内核和板级硬件 | 优先复用 Linux、Qualcomm 和 [Armada 内核补丁](https://github.com/armada-os/armada/blob/dfed5d61e344c473c6e3c654f4090d7f618f3a5a/packages/kernel/patches/series) 的共用部分 | 保留经本机验证的引脚、稳压器、时钟、面板、触控、无线、声音和 Type-C 差异。让设备树描述硬件，驱动处理硬件事件，用户空间服务只负责必要的初始化和策略。 |
| 平板输入和桌面 | KDE、Steam、InputPlumber 和外接手柄 | 平板没有内置手柄。只跳过匹配本机的[内置控制器初始化](../armada/device-config/90-opd2515-no-internal-controller.conf)，保留 USB、蓝牙、键鼠、触屏和虚拟键盘。保留桌面回退入口。 |
| 交付和更新 | 锁定上游镜像并用 Actions 生成分段 rootfs | Agent 从每台设备自己的 ColorOS 采集所需固件、本机蓝牙地址和扬声器校准。固件、地址、校准、凭据和原始日志均不入库。未经验证不直接套用其他设备的分区或更新程序。 |

[官方支持表](https://armadaos.dev/devices/supported-devices/)没有列出这台平板和 SM8845。实测 Linux 已识别本机，桌面和游戏能运行。锁定版 Armada 原先将机型识别为 unknown。安装分支配置后，#194 实机已能识别 OPPO Pad Mini、SM8845 和 CPU 分组。填表只能让上层知道它是谁。每项驱动、服务和性能策略还要分别验证。未找到面向 OPD2515 的官方完整移植教程，以下顺序是本项目的维护安排。

## 对照基线

- 当前系统输入为 `20261109.dfed5d6`，准确摘要见构建锁。上游更新先做源代码对照，不顺带更换镜像、内核或 Steam。对比其他版本时同时记录两端版本。
- [内核 #188](https://github.com/Axiang-dev/oppo-pad-mini-linux-kernel/tree/378ab7b763d177058c4a6f28c233898bbc04b40d) 为 `7.4.0-rc1-opd2515-maint4`。[直接基线到 #188](https://github.com/Axiang-dev/oppo-pad-mini-linux-kernel/compare/6a876df4686788cd39128b62d7fcbff62f39278f...378ab7b763d177058c4a6f28c233898bbc04b40d) 有 21 个提交、116 个文件。直接基线已含 Qualcomm for-next 的改动。先分清内核自身、外部模块、启动脚本和系统服务的归属。
- 保留父分支中的文件系统扩容、[Turnip](../armada/device-config/turnip-proton.py) 与 [Steam 初始化修复](../armada/device-config/steam-setup.py)。旧系统上的测试结果不能代替新镜像的测试。[配套内核分支](https://github.com/Axiang-dev/oppo-pad-mini-linux-kernel/tree/port/opd2515-armada-alignment)从 #188 分出。文档修订不更换运行内核。将来要采用新的内核和模块时，在本仓库单独更新锁定提交。

## 顺序与验收

每项改动单独提交。同批功能写完再集中编译和离线测试，有恢复路径后再做实机测试。以下“待做”包含已有功能的复核，不表示功能全部失效。

| 序号和进度 | 对照与动作 | 通过条件和失败处理 |
| --- | --- | --- |
| 01 [实机识别通过，整镜像待验](experiments.md#native-test-194-installed-profile) | 在上游的设备表和配置目录加入 OPD2515。覆盖云端镜像、本地全新构建和缓存复用。 | 核对实机的型号、ID、SoC，其他设备和未知机型输出不变，重复组装一致。脚本漂移时停止构建，回退到原始识别脚本。 |
| 02 [已核对正式 7.4 和 317 个补丁，四个重叠文件需人工处理](opd2515-kernel-delta.zh-CN.md) | 对 #188 的 116 个文件、基线带入的 Qualcomm 依赖和上游补丁分别记账。区分可复用、板级必需、诊断、可删除和待测。 | 能解释每类改动的来源和依赖。对照正式 7.4 时保留 #188，先编译再对照启动。未验证不得批量删补丁。 |
| 03 [省电和均衡已实测，#197 和 #198 开机均衡档已核对](experiments.md#native-test-198) | 查 CPU 的两组调频策略、内核报告和 Armada 的核心选择程序。核对 powerd、休眠与温控读取。 | 先只验证拓扑，验证普通桌面和游戏可选的核集合。保持 IRQ、频率、电压、散热与充电限制原样，有差异先取消新增映射。 |
| 04 [继承 #189 的 #191 已连上 Wi-Fi 和蓝牙鼠标](experiments.md#wcn7750-driver-candidate) | 比较上游 WCN7750 蓝牙和 ath12k 支持与本机 UART、电源、固件和唤醒路径。 | 断线冷启、Wi-Fi 重连、蓝牙鼠标和手柄、反复睡眠唤醒。地址匹配只记录通过与否。失败退回 #188 的板级实现。 |
| 04A [官方菜单手动启动 #188 已通过](experiments.md#armada-efi-lab) | 保留 GBL、BDS 和 ColorOS，先用官方菜单转交 #188，单独验证成功后再试标准 EFI Stub。 | 冷启、双系统往返、固件、内存和回退全部通过后才考虑移除本地加载器。 |
| 05 [上游选项已接入，《Alien Swarm》默认 Devel 实测通过](experiments.md#native-test-194-alien-swarm) | 对照 [armada-game-launch](https://github.com/armada-os/armada/blob/dfed5d61e344c473c6e3c654f4090d7f618f3a5a/system_files/usr/libexec/armada/armada-game-launch) 与 Proton 容器的实际 ICD。核查 GPU、Mesa Turnip、DXVK 和 Steam。 | 《Alien Swarm》关卡能移动和开火，DXVK 选中 Adreno 829，游戏期间 GPU 时间增加。仅 630 使用其专用参数。没有等效证据就保留现有修复。 |
| 06 [#195 两项服务已启动，Manager 已识别 OPD2515](experiments.md#native-test-195-desktop) | 查 `armada-guestos` 和 `steamos-manager` 失败日志，分开复核 Steam 初次设置、商店及社区灰色菜单、Xwayland 与桌面会话。 | 从任务栏正常启动，首次和再次启动均能打开菜单，已有用户偏好得到保留。单独撤回有问题的服务改动，不清游戏库。 |
| 07 [三种手柄模式和一次集线器重接通过，手柄端口仍有重试](experiments.md#native-test-194-usb-hotplug) | 对照通用 UCSI 和本机 PMIC GLINK 的 USB 角色与供电事件。保留 CID 复查、超时和保护。 | 接集线器冷启、电脑直连、至少三次直接拔插及睡眠恢复。保留日志辨别自动恢复与手动干预。异常回退驱动，不强制供电。 |
| 08 [#197 已接入音频挂起恢复，回放待测](experiments.md#native-test-197) | 逐项核对高通音频驱动、ADSP、本机校准和开机服务。保持 /usr 持久化。 | 启动和睡醒有声、音量键正常、已安装 RPM 重启仍在。录音和外设路由单测。失败还原对应驱动或服务，禁止恢复整棵 /usr 的临时覆盖。 |
| 09 [#195 桌面触控实测通过，游戏模式待测](experiments.md#native-test-195-desktop) | 解开触控与 KDE 启动顺序的依赖。复核屏幕唤醒、选框残留和 Game Mode 返回桌面。 | 拔线触控冷启，120/144 Hz 唤醒，锁屏、触摸与鼠标松手正常，游戏模式可进可退。有黑屏或无法操作时继续默认 KDE，偶发问题不能以单次成功关闭。 |
| 10 [#195 到 #197 的目录副本更新和回退通过](opd2515-offline-update.zh-CN.md) | 核对 Actions、分段镜像、Agent、首启扩容和后续保留数据更新。合并重复的构建步骤，保留可复查的输入和摘要。 | 通用包不含个人数据和默认调试 Shell。对照可回退的安装、首次启动、重启、软件持久性和外设结果。只扩大现有文件系统，不更改 GPT。异常停止发版，继续使用原公开版。 |

## 官方 EFI 重构

[Armada EFI 0.8](https://github.com/armada-os/armada-efi/releases/tag/0.8) 是启动菜单。它尝试加载设备树驱动，扫描 `dtbloader/dtbs/qcom`，随后调用 `EFI/systemd/systemd-bootaa64.efi`。平板仍从 GBL 的 BDS 选择启动文件。不要把另一条路线的 [OpenABL 更新脚本](https://github.com/armada-os/armada/blob/fdc6f924ebd16b64755ea4af5fd219053e85a9ea/system_files/usr/libexec/armada/armada-efi-update) 用在这里，它会删除这条路线需要的 systemd-boot。

1. **先验证菜单和接力。** 用[离线组装脚本](../scripts/stage-armada-efi-lab.py)生成五个增量文件。首次验证使用 #188。平板上一次核实的路径为 BDS → `EFI/Armada/ArmadaLab.efi` → systemd-boot → `NativeTest195.efi`。在电脑上为 #196 和 #197 准备菜单时，改用与内核一致的板级 DTB，消除旧菜单树中 8 KiB 的 GPU 保留区重叠。直接选择原生入口也需要 `NativeRadio.dtb`、配套 img、根分区配置和五个无线文件。
2. **上机前先只读核对。** 检查实际 EFI 卷、可用容量、目标版本文件哈希和固件大小。核对已有同名路径、其他启动条目、默认选择和自动更新服务。有冲突先停。确认写入范围后只添加测试文件，不替换默认入口。首次选机可能写入 EFI 变量 `ArmadaDevice`。记录菜单显示、按键、设备树选择、进入桌面、直接启动目标版本和 Normal Boot 回 ColorOS 的结果。当前设备从 Normal Boot 恢复，不清空 EFI。
3. **再验证直接启动。** [离线检查](experiments.md#standard-efi-handoff-review)发现 #196 内置树会丢弃标准 EFI 内存交接信息。不能只给 img 换后缀。已加入[独立实验构建](../armada/early-boot/README.md#offline-efi-stub-experiment)，已检查早期无线固件、启动参数和外部设备树。上机前还要核对固件实际内存布局、保留区和低地址需求。只在独立测试条目里尝试 EFI Stub。要用串口确认进入 Linux，验证根分区、屏幕、触控和无线。菜单出现不代表这些已通过。
4. **最后对齐更新。** 验证断线冷启动、重复重启、双系统往返、版本回退和升级后应用保留。当前没有验证 OSTree 部署或自动回退。确认所有功能由上游接管后再删对应本地代码，安装流程继续保留每台设备自己的固件。

## #195 性能管理和触控

装好本批系统文件后，在应用菜单搜索 **Armada 性能管理**。第一次打开只读取状态，取消不会改变设置。日常建议用均衡。省电会压低两组 CPU 和 GPU 的频率上限。性能档会让自动模式下的 GPU 保持最高档，发热和耗电可能增加。原来手动指定过 GPU 频率的用户，可以单独选「恢复 GPU 自动调频」。切换性能档不会取消手动频率。新版面板显示两组 CPU 实际调频策略，以及 GPU 的内核频率范围和调频方式。手动目标没有生效时会提示差异。这里的范围不能当成游戏实时频率。

[桌面菜单](../armada/device-config/opd2515-power.py)调用系统自带的 `armada-power`。SteamOS Manager 通过原有接口访问同一个服务。KDE 电池栏还有独立的 tuned 控件，不能根据那个滑块判断 Armada 的当前档位。Turnip 负责选择游戏使用的图形驱动，性能档位决定频率范围。两者可分别调整。

[上游策略](https://github.com/armada-os/armada/blob/dfed5d61e344c473c6e3c654f4090d7f618f3a5a/system_files/usr/share/armada/power-profiles.conf)没有 SM8845 专属降频表。沿用上游通用比例，再由服务从本机支持的频率中选档。保持原厂电压、温控和充电保护。不要从其他掌机复制功耗或散热参数。[离线结果](experiments.md#native-test-195)给出各档请求上限。实际游戏频率还受负载与温度影响。

## #197 和 #198 集中测试内容

参考 #195 的实测记录。保留上游的 `armada-powerd`、TuneD、SDDM 和 SteamOS Manager。检查顺序如下。

1. 直接从 BDS 冷启，检查内屏、CPU 两组 governor 和 GPU 频率上限。等 TuneD 启动后再次读取，切换图形菜单的三个档位，最后恢复均衡和 GPU 自动控制。只对 TuneD 隐藏与出厂摘要一致的三个内置策略中的 CPU governor，保留用户自定义策略。
2. 播放声音，检查系统启动日志中功放、声卡和扬声器服务的顺序。分别在播放中和静音空闲时睡眠，醒来再播放，核对音量和扬声器反馈。延迟注册最多额外等两秒，不重复写功放。检查已安装 RPM、蓝牙鼠标、USB 热插拔、触控和亮度。
3. 先用 KWin 自报信息确认渲染器为 Adreno 829。遇到闪屏先关屏并保留日志。画面稳定后再分别验证 120 和 144 Hz 睡眠唤醒，检查画面、电源键和松手后的桌面选框。诊断镜像单独启用上游同步休眠选项，并只给已知版本的 Plasma 桌面进程替换选框关闭逻辑。新版本 QML 自动跳过。
4. 从桌面使用官方入口转入游戏模式再返回。确认触屏方向和外接手柄操作。启动选择只保留到本轮结束，重新开机回到 KDE。运行期间对 `/etc/sddm.conf.d` 的编辑同样只在本轮有效。自定义旧入口保留原设置。
5. 从 Steam 进入《Alien Swarm》，查 DXVK 和 Adreno 829 负载，再测试按游戏选择驱动。检查手动指定驱动和自定义 Proton 配置未被覆盖。保留历史上成功的 #194 游戏记录，单独记 #197 的结果。

[增量工具](../scripts/stage-armada-update.py)只在电脑上准备指定的 EFI、菜单和板级设备树、模块、Turnip、蓝牙助手、Gamescope 会话和性能面板文件。[检查工具](../scripts/inspect-armada-update.py)默认只查电脑上的文件，指定设备后再只读核对平板上的旧文件、空闲空间和禁止覆盖的路径。保留五份引导无线固件、机型配置、本机校准、macOS 和游戏。调试镜像带管理员串口，不能作为公开安装包。

## 下次接着做

[#199 面板时序候选](experiments.md#native-test-199)已离线构建和回退，补回原厂亮屏时的 30 和 120 毫秒等待。先把进入桌面、锁屏再点亮、整机睡眠、退出桌面分开记录。机主回忆关机或重启时也偶尔花屏，旧日志只能确认显示链路在重新配置。还需同时验证 KWin 使用 Adreno 829、Xwayland 和 Steam 正常启动。保留系统库的原始文件，检查应用更新和唤醒。后续在相同的桌面配置下评估去掉 #198 临时恢复的诊断中断。不要为了复现闪屏而强制退回软件渲染。确认显示稳定后接着做上面的声音、无线、游戏和休眠检查。

[配置对照和验收清单](opd2515-kernel-config.zh-CN.md)已覆盖 #188 实机与 #190、#191、#193 构建配置。#191 继承 #189 的无线修改和 #190 的 GuestOS 修正。[#191 实机记录](experiments.md#native-test-191)已确认从 BDS 直接启动成功，当时菜单指向 #188。平板 EFI 现仅保留 [#198](experiments.md#native-test-198) 一套 Armada 启动文件和 macOS，官方菜单已指向 #198。后续按功能分别提交，集中编译和验证一个候选。遇到回归时单独撤回对应提交，缩小范围。跳过单独刷入 #192，直接用包含 RFCOMM 的 [#193](experiments.md#combined-desktop-candidate-193) 检查声音、输入、网络、存储，再回归集线器、睡眠和游戏。[实测 #193](experiments.md#native-test-193) 已进入 KDE，触控、蓝牙鼠标、声音和 8 GiB 交换空间可用，启动循环未复现。[#194 直启](experiments.md#native-test-194)已验证内存保留区不再重叠，六个 UFS 逻辑盘均启用 BFQ。上游手柄预加载和按设备自动加载替代两个本地服务。该版包含[调试串口退出修正](experiments.md#diagnostic-console-stop)，[一次桌面睡眠唤醒](experiments.md#native-test-194-suspend)已通过，仍需测带集线器的冷启动、睡眠唤醒和重启耗时。不要把系统锁指到尚未验收的内核。

第 04A 项已从 ColorOS 只读核对，最早使用的 #188 是唤醒修正版。保留现有默认入口和 UniXNU。已检查路径和更新服务，新增五个文件并在重新挂载后核对通过。已在 BDS 选 ArmadaLab.efi，用户看到官方菜单并按电源键确认，串口确认 #188 和 KDE 会话已启动。见[实机记录](experiments.md#first-armada-menu-boot)。下一步单独评估 EFI Stub 直接启动。#188 仅作历史基线，平板不再保留此入口。

第 02 项已清理两批诊断代码。#196 已移除显示组件空匹配的临时处理，实机显示和正式版高通基线依赖仍需核对。第 03 项已按本机两组调频数据和上游规则填入 BIG=0-7、PRIME=6-7。默认不强制绑核。小核组留空，选择 little 时上游会用全部核心。已在 #194 装好机型配置并核对可选核心集合。游戏负载下还要核对实际调度和已保存的 prime 选项。第 04 项已做出 [#189 无线候选](experiments.md#wcn7750-driver-candidate)。蓝牙沿用 Armada 的 WCN7750 通用处理，保留平板的 6 路供电、校准和关断顺序。Wi-Fi 先应用 Armada 的 25 个原始补丁，再适配本机供电和固件。两者共用 5 路供电，真机要检查单独开关一项时另一项是否仍能使用。系统构建锁仍在 #188，不能把新分支上的源码测试当成已安装的结果。

## 构建注意事项

[公开附件清单](../armada/opd2515-release-assets.json)仍指向 Preview 2 的 #184，[本地默认锁](../armada/opd2515-build.lock.json)仍是 #188。两者不能混用。开发分支有[单独的内核配置](../armada/opd2515-candidate-kernel.json)，目前是 #199 的内核源码，平板仍运行 #198。后续启动脚本已改，旧的本地 #196 镜像只用于对照。

在 GitHub Actions 里对本分支手动运行 [Build OPD2515 ArmadaOS rootfs](../.github/workflows/armada-rootfs.yml)，同一次任务先生成启动附件，再用同一批摘要制作系统，最后产生三份配套产物。只在任务临时目录生成新锁。开发版不走 Release 下载，不自动发布。

- `opd2515-boot-assets` 提供 EFI、内核和配套模块。
- `opd2515-rootfs-candidate` 提供分段镜像和校验清单。
- `opd2515-candidate-agent` 内的 `scripts/armada-agent.ps1` 读取这次生成的新锁。准备时用 `-AssetsDirectory` 和 `-RootfsDirectory` 分别指定前两份产物的解包目录。只做增量更新时无需走整盘安装。

本地已测试拒绝混用、漏件和内容变化。[云端完整流程](experiments.md#development-build-pairing)还未运行。

## 第 01 项的边界

[组装脚本](../armada/stage-opd2515-profile.py)只在离线系统副本上登记[机型](../armada/device-config/oppo-pad-mini.conf)。[实测方法和摘要](experiments.md#opd2515-profile-in-an-isolated-root)记录了这次的输入和输出。后续换底包要先核对设备识别脚本、默认配置、手柄预加载清单及其调用者，不能只重填校验值。

旧系统的旋转、缩放、双屏初始化标记都含旧设备 ID。直接切换机型会触发上游桌面重新初始化。组装脚本会迁移三份已知格式的标记，保留权限和所有者，遇到不认识的格式就停止。[实机迁移后](experiments.md#native-test-194-installed-profile)，上游桌面初始化程序已识别全部三个标记。仍需实测下次登录能否保留用户布局。未开启 OpenABL 更新。

## 交接与撤回

1. 先看[实验索引](experiments.md)里最近一次完成到了哪一步。每项记录输入、差异、测试方法、结果、未覆盖范围和下一步。区分源码检查、模拟、真实硬件和用户反馈。
2. 在新分支独立提交，每次推送核对分支和提交。失败只撤回对应小改动。发布版不包含调试串口命令行。设备写入遵守 [AGENTS.md](../AGENTS.md) 的授权和范围。
3. 若要替换已验证的本地补丁，至少提供上游等效实现、针对性测试及回退办法。若只是为了少几行代码，保留能正常工作的路径。
4. 只有启动、应用持久性、游戏、无线、音频、USB、睡眠、安装和回退的结果都清楚，并比较过主线与此分支的回归风险后，才提议合并。这里的步骤不触发合并或发布。
