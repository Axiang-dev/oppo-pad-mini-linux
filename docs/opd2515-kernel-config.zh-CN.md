# OPD2515 内核配置对照

这次从 Armada 桌面镜像自带的 Linux 7.2.6 提取完整配置，与平板实际运行的 #188 和 #190 的构建配置比较。#190 是开发分支候选。平板和系统构建锁仍为 #188。

## 结论

两份 GuestOS 镜像 `ArchLinux.sqsh` 和 `ArmadaMesa.sqsh` 都是 Zstd 压缩的 SquashFS。#188 有通用解压库，缺少 SquashFS 调用它的代码。实机日志显示挂载第一份镜像时失败。#190 已编入 `zstd_wrapper.o`。要在平板上实际挂载两份镜像并看到合并目录，才能确认整个服务恢复。

| #190 的调整 | 依据和验证边界 |
| --- | --- |
| [SquashFS Zstd](https://github.com/Axiang-dev/oppo-pad-mini-linux-kernel/commit/a19cf25a6) | 编入内核。保留现有 loop、OverlayFS 和 Zlib 支持。 |
| [FEX 与 Proton](https://github.com/Axiang-dev/oppo-pad-mini-linux-kernel/commit/c2a7420cd) | 上游有两份 FEX 注册文件，启用 binfmt_misc 模块、NTSYNC 和进程子任务查询。游戏兼容性仍需实测。 |
| [外接手柄](https://github.com/Axiang-dev/oppo-pad-mini-linux-kernel/commit/975f6a250) | 补上 HIDRAW、joydev、Steam、微软、任天堂、索尼和多种手柄的震动支持。保留平板原有的触控和无内置手柄设置。 |
| [压缩固件](https://github.com/Axiang-dev/oppo-pad-mini-linux-kernel/commit/5339f9479) | 为文件系统里的固件启用 XZ 和 Zstd 回退。继续优先读原始文件，保留每台设备从 ColorOS 采集的资料。 |
| [构建检查](https://github.com/Axiang-dev/oppo-pad-mini-linux-kernel/commit/e831a2f2a) | 在 Kconfig 处理依赖后核对 26 项设置，另查模块产物。原 #188 有 19 项不满足这份清单。 |

## 完整差异表

[实机 #188](opd2515-armada-running188.txt) · [候选 #190](opd2515-armada-190.txt)

| 与 Linux 7.2.6 原版比较 | #188 实机 | #190 编译前解析结果 |
| --- | ---: | ---: |
| 两边配置名并集 | 10497 | 10488 |
| 仅原版列出 | 380 | 382 |
| 仅平板列出 | 299 | 290 |
| 原版启用、平板明确关闭 | 72 | 59 |
| 原版关闭、平板启用 | 63 | 63 |
| 内置与模块不同 | 145 | 144 |
| 数值或字符串不同 | 10 | 9 |
| 差异合计 | 969 | 947 |

原版列出 10198 项，#188 列出 10117 项，#190 列出 10106 项。不同内核、工具链、调试选项和依赖会改变哪些配置名可见。两列差额不能当作修复数量。另有 9 行 `request_only` 只标记上游要求与平板不一致，不计入合计。表中 y 是内置，m 是模块，n 是明确关闭，短横线表示没有列出。字符串只保留类型，比较时用原值。

两份上游配置片段分别为 [request_1，桌面镜像锁定版](https://github.com/armada-os/armada/blob/dfed5d61e344c473c6e3c654f4090d7f618f3a5a/packages/kernel/config/armada-kernel.config.overrides) 和 [request_2，Linux 7.4 参考版](https://github.com/armada-os/armada/blob/5fe5bafb3743eef51ed72998622ef484412b497c/packages/kernel/config/armada-kernel.config.overrides)。片段记录构建要求，实际生效结果还取决于 Kconfig。#190 列采用内核仓库编译检查参数，关闭调试信息，清空外部固件路径和 initramfs 输入。

## 哪些差异需要保留

- 本机触控服务要在早期启动环境复制和加载 `uinput.ko`，因此保留模块。上游使用内置模式。
- 本机 Wi-Fi 的 AHB 支持在外部 ath12k 模块单独编译。基础配置里关闭此项不能推断 Wi-Fi 缺失。
- 继续使用本机内置设备树、屏幕与 GBL 启动方式。暂不替换供电、温控、内存布局和内核命令行。
- 下一批分别评估 exFAT、NTFS3、UTF-8、网络策略路由、UCLAMP 调度和内存压力监控。单独排查 steamos-manager 权限错误及交换空间的启动顺序，暂时没有证据表明它们由 Zstd 引起。

## 复现

在内核源码目录用 `scripts/extract-ikconfig` 解出 Armada 自带的 `usr/lib/modules/7.2.6/vmlinuz` 配置。在平板上解压 `/proc/config.gz` 得到实机配置。将两份上游配置片段按上述顺序保存。在本仓库运行下列命令，原始配置留在本地。

```bash
python3 scripts/compare-armada-config.py armada.config running188.config up0.frag up1.frag > running188.txt
python3 scripts/compare-armada-config.py armada.config 190.config up0.frag up1.frag > 190.txt
python3 tests/check-armada-config-audit.py
```

## 上机验收

使用匹配的 #190 内核和 maint6 模块，保留 #188 的完整入口。冷启动后检查 `systemctl status armada-guestos`、两份只读挂载及 `/usr/share/guestos/fex-mesa` 的 OverlayFS。查看 FEX 注册、`/dev/ntsync` 和实际手柄输入，再测 Steam 启动、游戏进关、触控、Wi-Fi、蓝牙和休眠唤醒。只更新内核文件会遗漏新增模块。