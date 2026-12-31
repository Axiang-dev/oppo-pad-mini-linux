# 已完成 · OPPO Pad Mini P0 到 P2

[正在做和中断位置](opd2515-active.zh-CN.md) · [未完成和发布检查](opd2515-pending.zh-CN.md) · [上游维护计划](opd2515-upstream-plan.zh-CN.md)

截至 2026-12-31。这里按**动作和版本**登记已经得到的结果。编译只证明产物生成，离线演练检查目录副本，读回只证明写入一致，机主确认才算实际看见、听见或能操作。下表中的历史通过项都保留原版本。

## [2027-01-01 · 安装偏好](experiments.md#assisted-first-boot-preferences)

两份 32 GiB 空白文件系统分别扩至 96 和 192 GiB，容量读回和一致性检查通过。模拟本机适配包内七个文件的摘要全部通过，串口在伪终端显示登录提示。保留已有管理员调试版，普通安装可选择手动开启登录。

## [#203 早期无线加载及重新构建](opd2515-203.zh-CN.md)

沿用 #202 的驱动。启动时提前加载 socinfo，Wi-Fi 重试保留扬声器共用路径。已完成 EFI 读回及一次联网核对。独立源码重编通过，关闭和启用串口的两种启动包均完成离线校验。默认包不开放管理员命令行。

## [公开版安装助手](experiments.md#preview-2-assisted-install)

2026-12-31 在 Windows 实际下载并核验 Preview 2 工具 13 项，通过模拟 ADB 调用发行版 PowerShell 检查。8 项离线测试覆盖校验、复用、错误布局、计划改变和读回不完整。上游 `stable` 和 `latest` 的 ARM64 清单与默认锁一致。

## [#202 启动对照](experiments.md#native-test-202)

实机曾报音频通路 18、19 打开失败。重新初始化扬声器服务后，播放计数恢复，机主确认浏览器抖音有声。音量提示音单独待查。Wi-Fi 重试时保留扬声器共用固件目录的修正已离线验证，尚未刷入。

串口确认 #202 进入 KDE，USB 已配置，Adreno 829 硬件渲染，144 Hz。Wi-Fi 因 socinfo 加载过晚失败，手动重试已联网。源码修正已通过两版驱动离线检查，仍需重新打包并实测开机联网。

修正 Type-C 和高通 DWC3 被编成模块的问题，增加构建检查。1,785 项和菜单重挂读回通过，再删除 #201 两个启动文件。macOS 16 个文件保持一致。

## [2026-12-30 · Linux 7.4 本地候选 #201](experiments.md#native-test-201)

Linux 7.4 版本已完成整树编译、1,788 项目录演练、写入和重挂读回。确认通过后删除 #200 两个启动文件，最终 31 个 EFI 文件清单一致，其中 16 个 macOS 文件未变。

## [#200 键盘接入记录](experiments.md#usb-keyboard-on-200)

机主确认键盘能用。集线器、VGN N75 及罗技接收器已枚举，键鼠接口由 hid-generic 接管。拔下后固件确认断电，主机总线注销，接回电脑后串口可用。

## [2026-12-30 更新](experiments.md#turnip-on-200-and-linux-74-conflict-rehearsal)

#200 实机测试版按游戏选择驱动。《Alien Swarm》用 Devel，《WRC 9》用 WinNative，两个游戏进程均有 GPU 计时，机主反馈正常。损坏临时清单后，Steam 运行环境回退到 Devel 并完成绘图。撤掉临时配置后单独更新 sda17 的 Turnip 助手，重启自动生成配置，默认 Devel，WinNative 可用。内核五个冲突文件已隔离合并，四个 ARM64 目标文件编译成功，串口 320 组模拟通过。

## 各次测试究竟通过了什么

| 版本 | 直接证据 | 验收边界 |
| --- | --- | --- |
| [#188](experiments.md#nativetest188-storage-and-alien-swarm) | 已有根文件系统扩容、Steam 启动修正和《Alien Swarm》硬件渲染实测，后续构建以它为对照 | 仓库默认构建，不对应公开 Preview 2 |
| [#191](experiments.md#native-test-191) 到 [#193](experiments.md#native-test-193) | 两项游戏服务恢复。机主确认 #191 的触控、蓝牙、声音及 Steam 菜单，#193 的蓝牙鼠标、触控和声音 | 当次启动通过。不能推断每次睡眠均能恢复 |
| [#194](experiments.md#native-test-194) | 机型识别、手柄三种模式、集线器重新接入、一次真睡眠及实际游戏 | 作为功能对照。端口读失败另记 |
| [#195](experiments.md#native-test-195-desktop) | 已进 KDE，触控正常，游戏服务已起，CPU 省电和均衡档得到实机对照 | 没有据此确认后续版本的 GPU 长时性能 |
| [#196](experiments.md#native-test-196) | 本地构建和离线检查 | 真机从 #195 直接到 #197，未独立启动 #196 |
| [#197](experiments.md#native-test-197) | 原生版编译、离线检查、从 #195 更新后重挂读回 1,795 项通过，真机到 KDE | **显示未通过**。进入桌面白条、闪烁和噪点。单独的 EFI Stub 没有上机 |
| [#198](experiments.md#native-test-198) | 1,788 项读回，另核对六个桌面文件及 28 个未动 EFI 文件，其中包括 16 个 macOS 文件。KDE、均衡档、无线、内置播放有记录 | 进桌面仍花屏。临时处理恢复画面，但 X11 异常。关屏点亮另复现彩噪，三指后单指又复现选框残留 |
| [#198 第二次桌面会话](experiments.md#native-198-desktop-control) | 同内核换 KWin 加载路径后，Adreno 829、144 Hz、X11 和选框正常。睡眠后机主确认四项正常，能打开 Clash、预装 Steam 和菜单 | 本次只改内存。游戏和集线器热插拔按要求跳过。锁屏偶发彩噪仍待查 |
| [NativeDesk198](experiments.md#separate-cold-boot-pair) | 成品内置的早期文件系统与源包一致，130 项仅两脚本变化，DTB 与原版一致。原 #198 和 #199 本地包复验通过 | 只完成离线核对，未写平板，冷启动未验 |
| [#199](experiments.md#native-test-199) | 原生包本地编译，四项产物摘要一致，17 个模块请求解析到 41 个对象，1,788 个文件的目录更新及撤回后字节、权限和属主一致 | **未上机**。[内核 Actions](https://github.com/Axiang-dev/oppo-pad-mini-linux-kernel/actions/runs/52328493024) 也已通过。只改面板完整初始化的两处等待，尚无实机结论。不能由源码合并推断设备已经更新 |
| [#200](experiments.md#first-boot-of-200) | 直接从 #198 升级。1,790 项重挂读回通过。机主确认第一次从 ColorOS 重启进入 KDE 画面正常。原装 KWin 使用 Adreno 829、144 Hz，保留实时调度和正常 Xwayland | **本次启动通过**。未确认断电冷启、长期稳定性、锁屏或真正睡眠。#198 的两个启动文件已按授权清除 |

## #200 已核对的交付内容

- **P0 显示**。[库加载修正](../armada/early-boot/sources/bin/armada-mesa)在 SDDM 前更新缓存。通过实际进程确认仍使用 `/usr/bin/kwin_wayland`，能力标记保留，主线程和屏幕线程均为 RR 1。库摘要与适配版一致，系统原库未变。`xdpyinfo` 连到正常的 Xwayland 显示。ARM64 离线验证覆盖配置刷新及兼容库缺失时的退回。
- **P0 内核**。#200 去掉 #198 为对照带回的显示中断探针。八组时序下，本机 TE 寄存器写入与 #195 匹配，通用写入与高通基线匹配。#199 的两处面板等待保留。对正式 7.4 复查无文本冲突，叠加 317 个补丁后仍有 5 个文件需人工处理。
- **P0 安装**。[增量演练](opd2515-offline-update.zh-CN.md)检查了机主自定义文件拒绝路径，部分目录副本回退后原有 69 个路径、内容、权限和属主一致。真机 sda16 写入 87,777,855 字节，sda17 写入 105,372,748 字节。第一次读回通过后才清除旧启动文件。再次重挂读回通过，28 个保留 EFI 文件中含 16 个 macOS 文件，均未改变。六个 UFS 逻辑盘启用 BFQ，Clash 在 ext4 上，RPM 校验通过。
- **P1 性能与服务**。实机均衡档两组 CPU 上限分别为 3,321,600 和 3,436,800 kHz，GPU 自动范围 195–1,225 MHz。GuestOS、SteamOS Manager、TuneD 和 armada-powerd 均活动。离线核对三档挂起恢复、PRIME 保存和覆盖退出、手动 GPU 档位及恢复自动。Windows 暂存先关闭文件再发布。
- **P1 无线及 P2 手势和游戏模式**。无线网卡状态为 up，蓝牙已上电，扬声器声卡存在。Plasma 读取的选框修正与已在 #198 临时连测三次通过的副本一致。已修正 Gamescope 只收到半截回应时超时不回桌面的问题。正常退出、自定义配置、截断响应和关机分支通过离线检查。以上不替代实机交互。

## P0 · 机型、内核和启动

| 编号 | 落点和处理 | 证据与范围 |
| --- | --- | --- |
| 01 机型 | [组装脚本](../armada/stage-opd2515-profile.py) 和 [机型配置](../armada/device-config/oppo-pad-mini.conf) 让上游设备表匹配 OPPO Pad Mini OPD2515，使用 SM8845 和 `oppo-pad-mini`。迁移已知版本的旋转、缩放和双屏标记 | [#194 实机迁移](experiments.md#native-test-194-installed-profile) 后上游能识别三份标记。保留 ColorOS 和 GBL/BDS，未启用 OpenABL 更新 |
| 02 内核差异 | [静态对照](opd2515-kernel-delta.zh-CN.md) 分离高通基线、正式 7.4 和 Armada 补丁。早期画面探针已在构建配置中关闭，通用路径清理分批完成 | #199 与高通基线差异 147 个路径，对正式 7.4 的文件级合并未发现文本冲突。叠加 317 个补丁时发现 5 处，处理仍未结束。#198 为对照恢复过八个显示文件 |
| 04A 引导 | [官方菜单](experiments.md#first-armada-menu-boot) 可以手动选择并转交本地加载器。[标准交接审查](experiments.md#standard-efi-handoff-review) 分开记录 EFI Stub | 官方菜单曾进 #188。#197 和 #198 实际都由原生入口进入。保留独立 DTB 及五份无线固件依赖 |
| 存储与应用 | #188 在已有分区内扩展 ext4。#194 核对 UFS 调度。扬声器文件改为局部处理，不再用内存覆盖整个 `/usr` | [扩容记录](experiments.md#nativetest188-storage-and-alien-swarm) 不涉及改 GPT。[本轮复核](experiments.md#native-198-desktop-control)六个 UFS 逻辑盘均为 BFQ。原有 Clash 2.6.0-1 在 ext4 上，重启后 RPM 校验和打开窗口均通过。尚未做新 RPM 安装及升级 |

## P1 · 性能、无线和游戏

| 编号 | 落点和处理 | 证据与范围 |
| --- | --- | --- |
| 03 CPU 和 GPU | 复用上游管理服务，BIG 为 0–7，PRIME 为 6–7，默认不强制绑核。#195 已实测切档 | [#197 和 #198](experiments.md#native-test-198) 进入桌面后两组 CPU 为 conservative，均衡上限 3,321,600 和 3,436,800 kHz。GPU 自动范围 195–1,225 MHz。本次 #198 菜单睡眠前后这组读数一致，未测负载 |
| 04 WCN7750 | [无线候选](experiments.md#wcn7750-driver-candidate) 整合上游 ath12k 的 25 个补丁与 QCA 蓝牙通用逻辑。保留本机 UART、六路蓝牙供电、校准和关断顺序 | #191 起有实机联网和蓝牙记录。#198 机主确认 Wi-Fi、蓝牙鼠标。两者共用五路供电，仍需独立开关对照 |
| 05 Turnip | 上游驱动选择和 Proton 容器 ICD 已接入。跳过不能识别 Adreno 829 的 Stable 26.2.6 | [#194 的游戏 630](experiments.md#native-test-194-alien-swarm) 默认 Devel 实测关卡可玩，两次 4 秒采样 GPU 时间有增加。WinNative 只证明能枚举，不能承诺逐游戏自动选出最佳驱动 |
| 06 Steam | [#188 首次设置](experiments.md#steam-desktop-setup-on-nativetest188) 修正跳过流程引起的灰色菜单。#191 补齐 SquashFS Zstd，恢复 GuestOS 和 SteamOS Manager | #191 实测商店与社区能点。[本次 #198](experiments.md#native-198-desktop-control) 两项服务均正常，预装客户端从任务栏打开，商店、社区和库可用 |

## P2 · 外设、声音和触控

| 编号 | 落点和处理 | 证据与范围 |
| --- | --- | --- |
| 07 USB OTG | 热插拔按 Linux 设备匹配加载手柄驱动，移除两个手柄预加载服务。板级保留 CID 重查、角色切换等待上限、供电确认和温度保护 | [#194 测试](experiments.md#native-test-194-usb-hotplug) 同一手柄的任天堂、索尼、微软模式和再插入能用。未证明三只不同手柄同时运行 |
| 08 音频 | [#197](experiments.md#native-test-197) 构建时在临时目录按顺序应用四份上游 AudioReach 补丁，再加本机反馈和校准。保留延迟注册等待 | #198 内置声卡已注册且实际听到声音。播放中的睡眠恢复、录音和外部输出另验 |
| 09 输入 | HBP 触控可在 KDE 以外建立输入设备，Gamescope 会话、触控恢复及桌面默认值有离线检查 | #195、#198 日常触控有实测。#198 单指和鼠标拖框曾正常，三指后再单指曾失败。加载新修正后机主连试三次均通过，见[本轮实测](experiments.md#native-198-desktop-control) |
| 电源 | 保留上游同步挂起选项和有源集线器保护，区分锁屏和整机睡眠 | [#194 实际睡眠](experiments.md#native-test-194-suspend) 成功一次、失败零次，SSH 重连，机主确认画面、触控、蓝牙和声音。#198 关屏时计数均为零。后来从桌面菜单睡眠，计数增加两次成功、零失败，出现过一次短周期 |

## 交付工具的离线检查

- [安装技能 6f38a08](https://github.com/Axiang-dev/oppo-pad-mini-linux/commit/6f38a08f9e85330f72576143a1b91f3053586688) 验证了 Preview 2 标签的 13 个工具文件。错分支、文件被改、缺卷、短下载和超长下载有拒绝测试。没有以新技能覆盖平板。
- [选框候选 a3a7658](https://github.com/Axiang-dev/oppo-pad-mini-linux/commit/a3a765870d73ad08edc5267bd6bb7e26c7700830) 只在诊断模式且原始 QML 摘要匹配时生效。ARM64 BusyBox 和主机生成结果一致，回调测试通过。旧镜像中的修正只负责关闭动画。

## 如何更新这份记录

每次新增一条写明编号、实际运行的版本、改动位置、验证动作、结果和不覆盖的情况。发生回归时保留旧的成功记录，给最新状态加上失败或待测的限定。改动未进入旧镜像时必须写明需要重新组装哪一层。
