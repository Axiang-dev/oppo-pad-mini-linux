# OPPO Pad Mini 的 Windows 安装指南

[English](installation.md) · [AI Agent 安装](agent-install.zh-CN.md) · [恢复指南](recovery.md)

本指南安装 **ArmadaOS Rootfs Preview 2**，适用于已经准备好双系统布局的 **OPD2515**。第一次安装先查[引导和分区](first-install.zh-CN.md)。若平板仍是原厂布局，或原 Armada 分区已用于其他系统，先停在检查阶段。

## 1. 准备电脑和平板

- Windows 需要 Python 3.11 或更新版本，以及 Android Platform-Tools。打开 PowerShell，确认 `python --version` 和 `adb devices` 都能运行。 [下载 Platform-Tools](https://developer.android.com/tools/releases/platform-tools)
- 从 BDS 选 **Normal Boot** 进入已 root 的 ColorOS，开启 USB 调试。用数据线直连电脑，在平板上允许 USB 调试。一次只连接一台待安装平板。ColorOS 内部存储约需留出 8 GiB，用于临时存放镜像。
- **本次安装会覆盖 `armada-root`。** 先备份要保留的个人文件。若要恢复旧 ArmadaOS，请留一份配套的根分区备份和 EFI 文件。

## 2. 下载同一版的文件

解压 [Preview 2 Windows 安装工具](https://github.com/Axiang-dev/oppo-pad-mini-linux/archive/refs/tags/opd2515-rootfs-preview2.zip)。另外建一个目录，把下表 **9 个文件** 放在一起，保留原文件名。分卷合计约 **6.71 GiB**。下载目录另留约 **8 GiB**，用于生成合并镜像和存放本机文件。 [Preview 2 发布页](https://github.com/Axiang-dev/oppo-pad-mini-linux/releases/tag/opd2515-rootfs-preview2)

| 文件 | 下载 |
| --- | --- |
| 分卷 1 和 2 | [part-00](https://github.com/Axiang-dev/oppo-pad-mini-linux/releases/download/opd2515-rootfs-preview2/armada-root.ext4.gz.part-00) · [part-01](https://github.com/Axiang-dev/oppo-pad-mini-linux/releases/download/opd2515-rootfs-preview2/armada-root.ext4.gz.part-01) |
| 分卷 3 和 4 | [part-02](https://github.com/Axiang-dev/oppo-pad-mini-linux/releases/download/opd2515-rootfs-preview2/armada-root.ext4.gz.part-02) · [part-03](https://github.com/Axiang-dev/oppo-pad-mini-linux/releases/download/opd2515-rootfs-preview2/armada-root.ext4.gz.part-03) |
| 三个校验文件 | [SHA256SUMS](https://github.com/Axiang-dev/oppo-pad-mini-linux/releases/download/opd2515-rootfs-preview2/SHA256SUMS) · [armada-root.ext4.sha256](https://github.com/Axiang-dev/oppo-pad-mini-linux/releases/download/opd2515-rootfs-preview2/armada-root.ext4.sha256) · [armada-root.ext4.gz.sha256](https://github.com/Axiang-dev/oppo-pad-mini-linux/releases/download/opd2515-rootfs-preview2/armada-root.ext4.gz.sha256) |
| 两个版本清单 | [opd2515-build.lock.json](https://github.com/Axiang-dev/oppo-pad-mini-linux/releases/download/opd2515-rootfs-preview2/opd2515-build.lock.json) · [opd2515-release-assets.json](https://github.com/Axiang-dev/oppo-pad-mini-linux/releases/download/opd2515-rootfs-preview2/opd2515-release-assets.json) |

分卷保持原样，工具会自动合并。电脑保持联网，便于工具下载同一版的五个启动和适配附件。

## 3. 安装并首次启动

1. 双击解压目录中的 `Install-Armada.cmd`。提示选择目录时，在文件管理器打开下载目录，点地址栏复制完整路径，粘贴到安装窗口后按回车。有与这台平板匹配、已校验的本机安装包时，也可选那个目录。
2. 工具检查机型、分区和镜像，再从当前 ColorOS 读取固件、扬声器校准和本机蓝牙地址。保管好生成的本机安装包，其中含设备专用数据。
3. 阅读写入计划，确认目标是这台平板的 Armada 分区。接受覆盖旧 ArmadaOS 数据后，输入 `INSTALL`。若预检报告旧 EFI 文件冲突，先停在 ColorOS 并保存旧系统的恢复文件。
4. 等待根镜像写入和完整读回，以及 EFI 文件校验。输出显示正在写入或读回时保持电源和数据线连接。验证完成后正常重启，在 BDS 选 `EFI/Armada/NativeArmadaLocal.efi`。
5. 进入桌面后可使用触控、联网和播放声音，也可接上自己的键鼠。初始文件系统为 32 GiB。有更大的 `armada-root` 分区时，可[选择文件系统容量](storage.zh-CN.md)。

## 4. 重装、故障和回退

- **从旧版更新到 Preview 2**。按同一套重装流程备份并安装，保留旧版恢复文件。安装器发现同名 EFI 内容不同时会停在预检。
- **传输中断**。明确提示可续传时，留在 ColorOS，并使用同一个安装包重试。写入、文件系统检查或读回报错时，保存终端输出并停止写入。
- **重启回 ColorOS**。在 BDS 选 **Normal Boot**。若要找回以前的 ArmadaOS 及数据，使用当时配套的根分区和 EFI 备份。 [恢复指南](recovery.md)

想用 PowerShell 分步检查和安装，可参考 [Agent 命令](agent-install.zh-CN.md#agent-命令)。本地构建见[维护者说明](opd2515-install-preparation.md)。
