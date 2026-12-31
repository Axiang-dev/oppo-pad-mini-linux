# OPPO Pad Mini 的 ArmadaOS

> 本分支的默认构建仍用 #188。[测试版 #194](docs/experiments.md#native-test-194) 已进入 KDE，睡眠唤醒正常，实测《Alien Swarm》使用 Turnip Devel 渲染。日常安装请使用 Preview 2 的安装器和配套文件。

[English](README.md) · [下载 Preview 2](https://github.com/Axiang-dev/oppo-pad-mini-linux/releases/tag/opd2515-rootfs-preview2) · [中文安装指南](docs/opd2515-user-install.zh-CN.md) · [上游适配计划与进度](docs/opd2515-upstream-plan.zh-CN.md)

在 OPPO Pad Mini（**OPD2515**）上原生运行 ARM64 Linux 和 KDE Plasma。平板搭载**骁龙 8 Gen 5（SM8845）**和 Adreno 829。这是非官方移植，开机可在 GBL 的 BDS 启动菜单中选择 ColorOS 或 ArmadaOS。 [OPPO 官方规格](https://store.oppo.com/cn/app/product/index?skuId=39996)

## 安装 Preview 2

本版支持在**已做好准备的 OPD2515** 上安装 ColorOS 与 ArmadaOS 双系统。平板需要已解锁的 Bootloader、能正常进入的 GBL/BDS、已 root 且开启 USB 调试的 ColorOS，以及现有的 `armada-esp` 和 `armada-root` 分区。建议先做[安装前检查](docs/first-install.zh-CN.md)，再下载镜像。**安装会覆盖 ArmadaOS 根分区，请先备份其中的数据和 EFI 文件。**

1. 下载并解压 [Windows 安装工具](https://github.com/Axiang-dev/oppo-pad-mini-linux/archive/refs/tags/opd2515-rootfs-preview2.zip)。另建一个文件夹，放入四卷镜像（共约 6.71 GiB）、三个校验文件和两个版本清单。 [九个文件的下载链接](docs/opd2515-user-install.zh-CN.md#2-下载同一版的文件)
2. 在 ColorOS 下连接电脑并允许 USB 调试。双击 `Install-Armada.cmd`，选中下载目录。工具会合并并校验镜像，再从这台平板读取固件、扬声器校准和本机蓝牙地址。
3. 看清写入计划后输入 `INSTALL`。安装校验完成后正常重启，在 BDS 选 `EFI/Armada/NativeArmadaLocal.efi`。要回 ColorOS，就选 **Normal Boot**。

安装后的文件系统初始为 **32 GiB**。已有分区更大时，可以[自选系统容量](docs/storage.zh-CN.md)。日常只用 ArmadaOS 的话，每次开机选它即可。当前安装范围是保留 ColorOS 的双系统。

### 让 AI 帮你安装

在 Codex 打开[主线源码](https://github.com/Axiang-dev/oppo-pad-mini-linux/archive/refs/heads/main.zip)解压后的根目录，输入「使用 `$install-opd2515-armada` 帮我从零安装 ArmadaOS，先推荐容量让我选，保留 USB 串口管理，写入前等我确认」。[安装技能](docs/agent-install.zh-CN.md)会引导你准备 GBL/BDS 和分区，自动获取、核验配套的 Preview 2 文件。需要保留的游戏或存档请先备份。[容量和串口说明](docs/agent-install.zh-CN.md#自选容量和管理员调试)列出了旧版软件重启后可能消失的限制。

维护进度见[正在做](docs/opd2515-active.zh-CN.md)、[已完成](docs/opd2515-done.zh-CN.md)和[未完成](docs/opd2515-pending.zh-CN.md)。[#200 首次从 ColorOS 重启](docs/experiments.md#first-boot-of-200)进入桌面画面正常，锁屏彩噪仍待验证。合并源码不更换公开镜像。

在 Codex、Claude Code 或 Cursor 中打开解压后的安装工具目录，发送下面这句话。 [AI Agent 指南](docs/agent-install.zh-CN.md)

> 请按 AGENTS.md 和 OPD2515 安装指南帮我安装。先只读检查 GBL/BDS 和现有分区，准备匹配的 Preview 2 文件，告诉我会写哪些分区、出问题怎么回退。等我确认后再写入平板，并带我完成首次启动。

## 功能支持

| 功能 | 支持范围 |
| --- | --- |
| 桌面与按键 | KDE Plasma、触控、亮度调节、音量键、短按电源键锁屏。 |
| 声音与网络 | 内置扬声器、Wi-Fi、蓝牙。 |
| USB 与手柄 | Preview 2 的 USB 集线器键鼠拔插后可用。早期版本也跑通了 2.4 GHz XInput 和蓝牙 PlayStation 模式。 |
| 中英文输入 | Plasma 屏幕键盘，实体键盘可用 `Ctrl+空格` 切换英文和拼音。 |
| 系统监视器 | 支持显示 CPU、Adreno GPU、内存和交换空间。镜像配置 8 GiB Swap。 |
| 充电与休眠 | 支持基础 USB 充电。早期版本通过过短时间睡眠测试，唤醒时偶尔会花屏。SUPERVOOC 和长时间电池休眠暂未纳入支持范围。 |
| Steam | 保留客户端，游戏兼容性随游戏而异。 |

[硬件状态页](docs/status.md)列出了 Preview 2 和早期版本各自的真机结果。

## 构建与恢复

- [版本更新记录](CHANGELOG.md) · [返回 ColorOS 或恢复旧 ArmadaOS](docs/recovery.md)
- [构建系统与启动文件](docs/opd2515-install-preparation.md) · [Linux 内核源码](https://github.com/Axiang-dev/oppo-pad-mini-linux-kernel) · [固件政策](firmware/README.md)
