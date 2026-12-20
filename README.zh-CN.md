# OPPO Pad Mini · ArmadaOS

[English](README.md) · [下载版本](https://github.com/Axiang-dev/oppo-pad-mini-linux/releases) · [内核源码](https://github.com/Axiang-dev/oppo-pad-mini-linux-kernel)

在 OPPO Pad Mini **OPD2515** 上原生运行 ARM64 ArmadaOS 和 KDE Plasma。平板搭载**骁龙 8 Gen 5（SM8845）**和 Adreno 829。已验证通过 BDS 在 ColorOS 与 ArmadaOS 之间切换。 [OPPO 官方规格](https://store.oppo.com/cn/app/product/index?skuId=39996)

## 安装 ArmadaOS

**先看你的平板是否符合条件。** 目前支持在已经准备好分区的 OPD2515 上安装 ColorOS 与 ArmadaOS 双系统。需要已解锁的 Bootloader、能启动 EFI 的 GBL/BDS、已 root 的 ColorOS，以及 `armada-esp` 和 `armada-root`。安装会覆盖原有 Armada 系统和数据，请先备份。

| 你想做什么 | 从这里开始 |
| --- | --- |
| 第一次安装或重装双系统 | [检查引导与分区](docs/first-install.zh-CN.md) → [准备安装包](docs/agent-install.zh-CN.md#agent-命令) → [安装、启动与恢复](docs/opd2515-user-install.zh-CN.md) |
| 给游戏留更多空间 | [自选系统容量](docs/storage.zh-CN.md)。初始文件系统为 32 GiB，可在已有根分区内扩展。 |
| 日常只进 ArmadaOS | [启动方式](docs/first-install.zh-CN.md#3-选择安装路线)。保留 ColorOS 作为恢复入口。当前安装器不提供移除 ColorOS 的单系统安装。 |

### 下载 ArmadaOS Rootfs Preview 1

[下载系统分卷](https://github.com/Axiang-dev/oppo-pad-mini-linux/releases/tag/opd2515-rootfs-preview1) · [下载 Windows 安装工具](https://github.com/Axiang-dev/oppo-pad-mini-linux/archive/refs/tags/opd2515-rootfs-preview1.zip) · [中文安装指南与 9 个文件直链](docs/opd2515-user-install.zh-CN.md)

1. 把四卷镜像（共约 6.71 GiB）、三个校验文件和两个版本清单放在同一目录。安装工具单独解压。
2. 进入 ColorOS 并连接电脑，在解压后的工具目录双击 `Install-Armada.cmd`，选择分卷目录。工具会合并并校验镜像、下载配套启动文件、提取本机固件和蓝牙地址。
3. 确认可以覆盖原 Armada 数据后，输入 `INSTALL`。安装完成后重启，在 BDS 选择 `EFI/Armada/NativeArmadaLocal.efi`。

本版保留 Steam。实测 ColorOS 为 `16.0.10.500`，其他版本按实际文件和布局检查。[云端构建](https://github.com/Axiang-dev/oppo-pad-mini-linux/actions/runs/50667014877)已核对 15 个附件的摘要。

### 让 AI Agent 帮你安装

用 Codex、Claude Code 或 Cursor 打开本仓库，发送下面这句话。

> 请按 AGENTS.md 和[安装指南](docs/agent-install.zh-CN.md)检查我的 OPD2515。先只读核对机型、GBL/BDS 和已有分区。有本机安装包就复用，否则按公开版流程准备。展示写入计划和恢复办法，等我明确同意后再安装。开机后帮我查看可用容量，扩容前单独问我。

## 已完成的适配

| 功能 | 真机结果 |
| --- | --- |
| 双系统与存储 | 根镜像刷写和完整读回、拔线冷启动、ColorOS 与 ArmadaOS 往返均已实测。 |
| 显示与触控 | KDE Plasma、触控、亮度调节、音量键和短按电源键锁屏已实测。 |
| Wi-Fi、蓝牙、音频 | WCN7750 联网、蓝牙配对和内置扬声器播放已实测。固件、蓝牙地址和音频校准从用户自己的 ColorOS 取得。 |
| USB 和手柄 | OTG 集线器、键盘、鼠标、2.4 GHz XInput 和蓝牙 PlayStation 模式已有通过记录。 |
| 输入法 | Plasma 屏幕键盘可用，实体键盘用 `Ctrl+空格` 切换英文和拼音。 |
| 内存与系统监视器 | 实测约 10.38 GiB 物理内存、8 GiB Swap。KDE 可显示 CPU、GPU、内存和交换空间，拖动窗口时 Adreno 占用会上升。 |
| 充电与睡眠 | 基础 USB 充电、部分睡眠及唤醒已实测。SUPERVOOC、长时间休眠和更多游戏的兼容性仍在验证。 |
| Steam | 早期桌面版已在真机运行《WRC 9》和《欧洲卡车模拟 2》。云端候选的 Vulkan 与游戏兼容性还需复测。 |

表中记录的是此前安装版本的真机结果。本次云端分卷未单独刷机。 [真机验证清单](docs/armada-deployment-checklist.zh-CN.md)

## 构建与参考

- [构建和打包](docs/opd2515-install-preparation.md) · [安装与恢复](docs/opd2515-user-install.zh-CN.md) · [固件及许可](firmware/README.md)
- [彩虹 Linux](https://github.com/Osilvfe/caihong-linux-rootfs)提供 CI 镜像分卷、校验和双系统文档的参考。

这是 OPPO Pad Mini 的非官方适配。内核仓库维护完整 Linux 源码，本仓库维护 EFI、系统镜像和安装工具。
