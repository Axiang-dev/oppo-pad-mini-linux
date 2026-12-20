# OPPO Pad Mini · ArmadaOS

[English](README.md) · [发布版本](https://github.com/Axiang-dev/oppo-pad-mini-linux/releases) · [内核源码](https://github.com/Axiang-dev/oppo-pad-mini-linux-kernel)

在 OPPO Pad Mini **OPD2515** 上原生运行 ARM64 ArmadaOS 和 KDE Plasma。设备搭载**骁龙 8 Gen 5（SM8845）**和 Adreno 829，通过 BDS 在 ArmadaOS 与 ColorOS 之间切换。[OPPO 官方规格](https://store.oppo.com/cn/app/product/index?skuId=39996)

## 用 AI Agent 安装

在 Windows 上用 Codex、Claude Code 或 Cursor 打开本仓库，发送这句话。

> 请按 AGENTS.md 和 docs/agent-install.zh-CN.md 帮我安装 ArmadaOS。先只读检查 OPD2515 和分区，下载同一版本的预编译文件，从我的 ColorOS 采集固件。列出写入计划，等我确认后安装，再带我完成 BDS 首次启动。

适用于已 root、开启 USB 调试并有现成 BDS、`armada-esp` 和 `armada-root` 分区的设备。已验证 ColorOS 16.0.10.500。准备系统需要 Windows 上的 ADB、Python 3.11 以上及 Ubuntu 24.04 WSL。Agent 使用预编译文件和官方 ArmadaOS 底包组装系统，无需现场编译内核。[AI 安装指南](docs/agent-install.zh-CN.md)

## 固件与硬件验证

| 项目 | 状态 |
| --- | --- |
| 双系统 | 32 GiB 根镜像整段写入及读回校验通过。新版 `NativeArmadaLocal.efi` 已实测拔线冷启动和返回 ColorOS。 |
| Wi‑Fi | 原生 Linux 已实测联网。安装器从目标平板采集 WCN7750 固件与板级数据，放进本机根镜像供启动时加载。 |
| 蓝牙 | 新版已实测配对。安装器从目标平板取得蓝牙固件和出厂地址，开机自动加载。 |
| 扬声器 | 新版已实测内置扬声器播放。安装器从目标平板取得音频固件与校准，开机自动加载。 |
| 显示和按键 | Plasma 桌面、触控、亮度、音量键和短按电源键锁屏已有实机记录。 |
| USB 与手柄 | 集线器、键鼠和 2.4 GHz 手柄已有实机记录。部分睡眠场景已测。 |
| 图形与内存 | Adreno 829 已工作。KDE 显示 CPU、GPU、内存和交换空间。实测约 10.38 GiB 可用物理内存和 8 GiB Swap。 |
| 中英文输入 | 已实测 Plasma 触屏键盘，以及实体键盘在英文和拼音之间切换。 |

验证来自一台 OPD2515。完整状态和版本范围见[真机验证清单](docs/armada-deployment-checklist.zh-CN.md)。原厂设备首次配置 BDS、创建分区、SUPERVOOC 和更广泛的休眠与游戏兼容性仍待验证。

## 构建与恢复

- [源码构建和按版本打包](docs/opd2515-install-preparation.md)
- [使用已有安装包手动安装](docs/opd2515-user-install.zh-CN.md)
- [恢复和历史诊断](docs/recovery.md)
- [固件处理说明](firmware/README.md)与[许可和署名](NOTICE)

这是 OPPO Pad Mini 的非官方适配。独立内核仓库保存完整 Linux 源码，主仓库维护 EFI、固件提取、系统组装和安装流程。
