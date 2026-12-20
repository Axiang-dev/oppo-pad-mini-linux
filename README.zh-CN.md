# OPPO Pad Mini · ArmadaOS

[English](README.md) · [下载版本](https://github.com/Axiang-dev/oppo-pad-mini-linux/releases) · [内核源码](https://github.com/Axiang-dev/oppo-pad-mini-linux-kernel)

在 OPPO Pad Mini **OPD2515** 上原生运行 ARM64 ArmadaOS 和 KDE Plasma。平板搭载**骁龙 8 Gen 5（SM8845）**和 Adreno 829。已验证通过 BDS 在 ColorOS 与 ArmadaOS 之间切换。 [OPPO 官方规格](https://store.oppo.com/cn/app/product/index?skuId=39996)

## 下载安装

**目前公开的 [Agent 预览版](https://github.com/Axiang-dev/oppo-pad-mini-linux/releases/tag/opd2515-agent-preview1)提供启动文件和适配包。** [云端构建](https://github.com/Axiang-dev/oppo-pad-mini-linux/actions/runs/50667014877)已把 32 GiB 的根镜像分成四卷，合计约 6.71 GiB。镜像保存在发行草稿中，因涉及 [Steam 等组件的再分发条件](firmware/README.md)暂未开放下载。仅下载公开预览版的五个附件无法安装完整系统。

1. **检查平板。** 需要已解锁的 Bootloader、可启动 EFI 的 GBL/BDS、已 root 的 ColorOS 和已有 Armada 双系统分区。先备份数据。[首次安装检查](docs/first-install.zh-CN.md)
2. **选择安装方式。** 已有匹配分卷或本机安装包时，使用 [Windows 安装指南](docs/opd2515-user-install.zh-CN.md)，无需 WSL。只有公开预览版附件时，可按[公开预览版说明](docs/agent-install.zh-CN.md#agent-命令)在 WSL 中组装系统。
3. **安装双系统。** 双击 `Install-Armada.cmd`。使用分卷时，工具会从本机 ColorOS 采集固件、音频校准和蓝牙地址。核对写入计划后，输入 `INSTALL` 会覆盖 `armada-root`，并部署 EFI 文件。安装成功后从 BDS 选择 `EFI/Armada/NativeArmadaLocal.efi`。

双系统已在准备好分区的 OPD2515 上通过真机测试。单系统安装和原厂分区调整尚未验证。ColorOS `16.0.10.500` 是实测版本，安装器根据本机布局和固件可用性判断能否继续。

### 用 AI Agent 安装

用 Codex、Claude Code 或 Cursor 打开仓库，发送这句话。

> 请按 AGENTS.md 和 AI 安装指南检查我的 OPD2515。先核对 GBL/BDS 和现有双系统分区。使用同版 rootfs 分卷，从这台平板的 ColorOS 提取固件和蓝牙地址。展示写入计划，等我同意后安装，并带我完成首次启动。

[AI 安装指南](docs/agent-install.zh-CN.md)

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
