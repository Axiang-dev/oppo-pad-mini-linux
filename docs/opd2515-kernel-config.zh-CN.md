# OPD2515 内核配置对照

这次从 Armada 桌面镜像自带的 Linux 7.2.6 提取完整配置，与 #188 实机、#190、#191 和 #193 构建配置比较。平板已经启动 #193，系统构建锁保留 #188。

## 结论

两份 GuestOS 镜像 `ArchLinux.sqsh` 和 `ArmadaMesa.sqsh` 都是 Zstd 压缩的 SquashFS。#188 有通用解压库，缺少 SquashFS 调用它的代码。实机日志显示挂载第一份镜像时失败。#190 已编入 `zstd_wrapper.o`。[实测 #191](experiments.md#native-test-191) 已挂载两份镜像，合并目录也已就绪。

| #190 的调整 | 依据和验证边界 |
| --- | --- |
| [SquashFS Zstd](https://github.com/Axiang-dev/oppo-pad-mini-linux-kernel/commit/a19cf25a6) | 编入内核。保留现有 loop、OverlayFS 和 Zlib 支持。 |
| [FEX 与 Proton](https://github.com/Axiang-dev/oppo-pad-mini-linux-kernel/commit/c2a7420cd) | 上游有两份 FEX 注册文件，启用 binfmt_misc 模块、NTSYNC 和进程子任务查询。游戏兼容性仍需实测。 |
| [外接手柄](https://github.com/Axiang-dev/oppo-pad-mini-linux-kernel/commit/975f6a250) | 补上 HIDRAW、joydev、Steam、微软、任天堂、索尼和多种手柄的震动支持。保留平板原有的触控和无内置手柄设置。 |
| [压缩固件](https://github.com/Axiang-dev/oppo-pad-mini-linux-kernel/commit/5339f9479) | 为文件系统里的固件启用 XZ 和 Zstd 回退。继续优先读原始文件，保留每台设备从 ColorOS 采集的资料。 |
| [构建检查](https://github.com/Axiang-dev/oppo-pad-mini-linux-kernel/commit/e831a2f2a) | 在 Kconfig 处理依赖后核对 26 项设置，另查模块产物。原 #188 有 19 项不满足这份清单。 |

## #191 与系统服务

#191 沿用 #190 的修正，模块目录为 `7.4.0-rc1-opd2515-maint7`。实机确认 SteamOS Manager 正常运行，追踪实例已启用内存不足事件。触控、蓝牙鼠标、扬声器和 Steam 商店、社区已通过首次检查。原交换服务仍有启动循环。#192 另补蓝牙文件传输所需的 RFCOMM 模块。

| 改动 | 依据和验证边界 |
| --- | --- |
| [SteamOS Manager](https://github.com/Axiang-dev/oppo-pad-mini-linux-kernel/commit/65d7a7f35) | #188 在创建 `/sys/kernel/tracing/instances/steamos-log-submitter` 时失败，内核缺少 tracefs。恢复上游追踪支持，保留原服务权限。 |
| [外接存储](https://github.com/Axiang-dev/oppo-pad-mini-linux-kernel/commit/c0764e541) | exFAT、NTFS3 用模块，内置 UTF-8。上机用已有测试盘只读检查中文文件名。 |
| [内存压力](https://github.com/Axiang-dev/oppo-pad-mini-linux-kernel/commit/cbb7fca38) | 沿用上游多代页回收与按需透明大页。平板强制使用内核命令行，补上上游启动参数 `psi=1`。 |
| [游戏调度](https://github.com/Axiang-dev/oppo-pad-mini-linux-kernel/commit/b4d7f0c50) | 为 powerd 提供进程和控制组的 CPU 利用率限制接口。sched_ext 需要 BTF，编译工具增加 pahole。不强制选择调度器或绑核。 |
| [策略路由](https://github.com/Axiang-dev/oppo-pad-mini-linux-kernel/commit/0ed5f34eb) 和 [网络规则](https://github.com/Axiang-dev/oppo-pad-mini-linux-kernel/commit/eb9ed8808) | 提供双栈多路由表、WireGuard、连接标记、nftables 和 NAT。没有写入代理配置或改动现有路由。 |
| [交换空间](../armada/device-config/opd2515-swapfile.service) | 单独修正系统服务顺序，等根文件系统重新挂载和目标路径就绪。保留 8 GiB。只换内核不会更新已安装的服务。 |

[实验记录](experiments.md#armada-desktop-kernel-and-swap-order)列出编译环境、配置摘要和独立回归测试。

## #193 合并测试

[这批内核](https://github.com/Axiang-dev/oppo-pad-mini-linux-kernel/commit/422660ee351659db108a4a017fee48026c821a2e) 使用独立目录 `7.4.0-rc1-opd2515-maint9`，包含 #192 的蓝牙 RFCOMM。[本地启动包](experiments.md#local-193-test-package)已完成编译和离线检查。17 项模块请求共涉及 41 个文件，版本均匹配。[GitHub 编译](experiments.md#github-build-results-for-192-and-193)也已通过。两边的内核版本和 1772 个模块的数量一致。平板已[写入带早期启动环境的本地包](experiments.md#nativetest193-installation)。[本次实测](experiments.md#native-test-193) 进入 KDE，触控、蓝牙鼠标和扬声器可用，8 GiB 交换空间正常，未发现启动依赖循环或缺模块日志。

| 项目 | 实机依据与验收 |
| --- | --- |
| 声音 | #191 能播放声音，但 Fedora 加载声卡时还会请求缺失的 `snd-seq`。补齐它和 MIDI 模块，再查启动日志和实际播放。 |
| 输入 | InputPlumber 需要 `iio_trig_hrtimer`。同时保留外接手柄，只在系统组装时略过三款掌机的内置手柄。不能据此推断陀螺仪已可用。 |
| 网络 | 通过 RNDIS 接收安卓手机共享的网络。另测集线器反复插拔，供电和角色切换策略保持原样。 |
| 存储 | 跟进上游的文件式 EROFS、Unicode 和 SMB 客户端。关闭旧版 SMB1 和 SMB2.0。用测试镜像和授权共享只读核验，启动时不挂载远端。 |
| 系统组装 | 旧底包和缓存路径都要更新交换服务。开机后核对 8 GiB 交换空间、`/tmp` 和依赖循环日志。仅更换内核不会更新系统服务。 |

## 完整差异表

[实机 #188](opd2515-armada-running188.txt) · [候选 #190](opd2515-armada-190.txt) · [候选 #191](opd2515-armada-191.txt) · [候选 #193](opd2515-armada-193.txt)

| 与 Linux 7.2.6 原版比较 | #188 实机 | #190 解析结果 | #191 解析结果 | #193 解析结果 |
| --- | ---: | ---: | ---: | ---: |
| 两边配置名并集 | 10497 | 10488 | 10494 | 10496 |
| 仅原版列出 | 380 | 382 | 212 | 180 |
| 仅平板列出 | 299 | 290 | 296 | 298 |
| 原版启用、平板明确关闭 | 72 | 59 | 41 | 35 |
| 原版关闭、平板启用 | 63 | 63 | 64 | 66 |
| 内置与模块不同 | 145 | 144 | 144 | 144 |
| 数值或字符串不同 | 10 | 9 | 8 | 8 |
| 差异合计 | 969 | 947 | 765 | 731 |

原版列出 10198 项，#188 列出 10117 项，#190 列出 10106 项，#191 列出 10282 项，#193 列出 10316 项。不同内核、工具链、调试选项和依赖会改变哪些配置名可见。各列差额不能当作修复数量。#190 另有 9 行、#191、#193 各另有 6 行 `request_only` 只标记上游要求与平板不一致，不计入合计。表中 y 是内置，m 是模块，n 是明确关闭，短横线表示没有列出。字符串只保留类型，比较时用原值。

两份上游配置片段分别为 [request_1，桌面镜像锁定版](https://github.com/armada-os/armada/blob/dfed5d61e344c473c6e3c654f4090d7f618f3a5a/packages/kernel/config/armada-kernel.config.overrides) 和 [request_2，Linux 7.4 参考版](https://github.com/armada-os/armada/blob/5fe5bafb3743eef51ed72998622ef484412b497c/packages/kernel/config/armada-kernel.config.overrides)。片段记录构建要求，实际生效结果还取决于 Kconfig。#190 列采用内核仓库编译检查参数，关闭调试信息，清空外部固件路径和 initramfs 输入。#191 和 #193 保留用于生成 BTF 的调试信息，同样清空外部输入。

## 哪些差异需要保留

- 本机触控服务要在早期启动环境复制和加载 `uinput.ko`，因此保留模块。上游使用内置模式。
- 本机 Wi-Fi 的 AHB 支持在外部 ath12k 模块单独编译。基础配置里关闭此项不能推断 Wi-Fi 缺失。
- 继续使用本机内置设备树、屏幕与 GBL 启动方式。保留供电、温控和内存布局。内核命令行仅增加上述 PSI 开关。
- 其他掌机的面板和声卡与本机无关。原版的 zram 方案也不直接替换本机磁盘交换文件。

## 复现

在内核源码目录用 `scripts/extract-ikconfig` 解出 Armada 自带的 `usr/lib/modules/7.2.6/vmlinuz` 配置。在平板上解压 `/proc/config.gz` 得到实机配置。将两份上游配置片段按上述顺序保存。在本仓库运行下列命令，原始配置留在本地。

```bash
python3 scripts/compare-armada-config.py armada.config running188.config up0.frag up1.frag > running188.txt
python3 scripts/compare-armada-config.py armada.config 190.config up0.frag up1.frag > 190.txt
python3 scripts/compare-armada-config.py armada.config 191.config up0.frag up1.frag > 191.txt
python3 scripts/compare-armada-config.py armada.config 193.config up0.frag up1.frag > 193.txt
python3 tests/check-armada-config-audit.py
```

## 上机验收

平板现用 #193 启动文件、配套 initramfs 和 maint9 模块。旧版入口已移除，恢复时从 BDS 选择 Normal Boot 回 ColorOS。冷启动后检查 `systemctl status armada-guestos`、两份只读挂载及 `/usr/share/guestos/fex-mesa` 的 OverlayFS。查看 FEX 注册、`/dev/ntsync` 和实际手柄输入，再测 Steam 启动、游戏进关、触控、Wi-Fi、蓝牙和休眠唤醒。只更新内核文件会遗漏新增模块。

再核对 `findmnt -t tracefs`、`systemctl status steamos-manager` 和日志实例。用 `cat /proc/pressure/memory`、`/sys/kernel/sched_ext/state` 和游戏控制组的 `cpu.uclamp.min` 检查实际接口。核对 `ip rule`、`ip -6 rule` 与现有代理。单独更新交换服务后查 `swapon --show`、`findmnt /tmp` 和本次启动的依赖循环日志。