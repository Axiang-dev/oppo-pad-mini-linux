# OPPO Pad Mini 原生 ArmadaOS

[English](README.md) · [版本发布](https://github.com/Axiang-dev/oppo-pad-mini-linux/releases) · [内核源码](https://github.com/Axiang-dev/oppo-pad-mini-linux-kernel)

在 OPPO Pad Mini **OPD2515 / 骁龙 8s Gen 4（SM8845）** 上原生运行 ARM64 ArmadaOS 和 KDE Plasma，通过 BDS 保留 ColorOS 双启动。一台运行 ColorOS 16.0.10.500、已配置 Armada 分区的平板完成了实机验证。

## AI Agent 一句话引导安装

用 Codex、Claude Code 或 Cursor 打开这个仓库，把下面一句发给 AI。

> 请按本仓库的 AGENTS.md 和 docs/agent-install.zh-CN.md 帮我安装 OPD2515 的 ArmadaOS。先只读检查平板，再自动准备和校验安装文件。列出写入计划，等我确认后再刷写，并带我完成 BDS 首次启动验证。

AI 可以从仓库准备镜像、提取你的平板固件、检查分区并执行已授权的安装。你只需处理
平板上的 USB 调试授权、写入确认和 BDS 启动项选择。现阶段适用于 ColorOS 已 root、
已有 BDS 与 Armada 分区的 OPD2515。首次准备安装包由 AI 在 Windows 的 Ubuntu 24.04
WSL 环境完成。[AI 安装指南](docs/agent-install.zh-CN.md)

## 手动安装

[Preview 2](https://github.com/Axiang-dev/oppo-pad-mini-linux/releases/tag/opd2515-preview2) 提供源码和校验文件。当前 Windows 安装入口接受预构建的配套安装包。现阶段适用条件是 ColorOS 已 root、电脑已获得 USB 调试授权，以及设备已有 BDS 和 `armada-esp`、`armada-root` 分区。

项目已在真机刷入并验证 32 GiB 根镜像和 `NativeArmadaLocal.efi`。构建流程使用目标机
自己的固件、扬声器校准和出厂蓝牙地址，在电脑上生成配套镜像。原厂状态设备还需要准备
BDS 与 Armada 分区，此流程另行验证。

- [已有 Armada 布局的平板怎么安装](docs/opd2515-user-install.zh-CN.md)
- [源码构建与刷入说明](docs/opd2515-install-preparation.md)
- [恢复和历史诊断说明](docs/recovery.md)

## 实机已验证

| 功能 | 结果 |
| --- | --- |
| 双系统启动 | 32 GiB 根镜像整分区读回 SHA-256 一致，ext4 检查通过。`NativeArmadaLocal.efi` 已验证拔线冷启动和返回 ColorOS。 |
| 显示与按键 | KDE Plasma、触控、屏幕亮度、音量键、短按电源键锁屏均可用。 |
| 声音与无线 | 内置扬声器能播放，Wi-Fi 和蓝牙可用。固件、校准和蓝牙地址从目标机读取。 |
| USB 与手柄 | 集线器、实体键盘、鼠标和 2.4 GHz 接收器可用。早期版本还验证了蓝牙手柄键位和部分睡眠唤醒后的 USB 恢复。 |
| GPU 与系统监视器 | Adreno 829 已工作。KDE 可显示 CPU、GPU、内存和交换空间，拖动窗口时 GPU 占用会变化。 |
| 内存与交换 | Linux 识别约 10.38 GiB 物理内存，8 GiB 交换空间已生效。 |
| 中英文输入 | Plasma 触屏键盘和实体键盘的英文、拼音切换均已实测。 |
| USB 串口 | Public 入口默认屏蔽 root 调试 shell 和串口登录。真机两项服务均显示 `masked-runtime`。 |

[部署与验收清单](docs/armada-deployment-checklist.zh-CN.md)记录了测试范围。首次安装 BDS 和创建分区、SUPERVOOC 快充，以及发布版的休眠、Vulkan 和 Steam 兼容性仍需进一步验证。

## 两个仓库

本仓库提供 ArmadaOS 构建、固件采集、EFI、根文件系统组装与安装工具。[内核仓库](https://github.com/Axiang-dev/oppo-pad-mini-linux-kernel)保存完整 Linux 源码和 CI。[构建锁定文件](armada/opd2515-build.lock.json)固定已验证的 #184 内核提交和 ArmadaOS 底包。

这是非官方社区移植项目。见[许可与署名](NOTICE)和[固件处理说明](firmware/README.md)。
