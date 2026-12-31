# 用 AI Agent 安装 ArmadaOS

## 从零开始使用 Codex

在 Windows 上下载并解压[当前主线源码](https://github.com/Axiang-dev/oppo-pad-mini-linux/archive/refs/heads/main.zip)，在 Codex 打开包含 `.agents` 的仓库根目录。输入下面一句话。

> 使用 $install-opd2515-armada 帮我从零安装 ArmadaOS。检查引导、分区和磁盘空间，已有文件能用就复用。给我看写入位置和会丢失的数据，等我确认后再安装。

只想检查时，改说「使用 $install-opd2515-armada 只读检查，先别下载镜像」。不允许任何下载时也请说明，助手会复用已校验的工具。公开标签的旧 ZIP 没有这个 Skill。

1. **准备平板**。原厂机先看同款 macOS 项目的 [GBL/BDS 部署与解锁](https://github.com/GuangYiDing/OPPO-Pad-Mini-macOS-Release/blob/main/docs/UNLOCK_AND_ROOT_GUIDE.md)和[分区教程第 2 步](https://github.com/GuangYiDing/OPPO-Pad-Mini-macOS-Release/blob/main/docs/FIRST_TIME_INSTALL.md#第-2-步备份-gpt无损缩小-userdata-并划出-p16-unixnu)。做好备份。Armada 要求[不同的分区布局](first-install.zh-CN.md)，不要照抄 macOS 的扇区、`unixnu` 初始化或写入命令。缺少 Armada 分区时助手会停下。
2. **让助手准备文件**。连接已 root 的 ColorOS，确认 `Normal Boot` 能回系统，在平板上允许 USB 调试。助手调用[安装入口](../.agents/skills/install-opd2515-armada/scripts/install.py)，按固定提交核对 13 个工具文件，按需下载并校验 9 个根镜像文件及 5 个附件。分卷约 6.71 GiB，另留约 8 GiB 给本机安装包。可指定缓存盘。无线固件、校准和蓝牙地址从本机采集，勿分享生成的安装目录。
3. **确认覆盖范围**。助手展示本次计划，确认后复查设备、分区、镜像和计划编号再交给 Windows Agent 写入。旧 Linux 应用、游戏和存档需要事先另存。安装后分别核对根镜像、本机固件及 EFI，再按提示从 BDS 首启。

这个 [Skill](../.agents/skills/install-opd2515-armada/SKILL.md) 对应公开 Preview 2（#184）。开发版 #203 仅有单独的原生启动构建流程。新入口已做离线演练，尚未走完一次从零到首启的真机安装。

## 使用其他 AI 助手

在 Windows 上用 Codex、Claude Code 或 Cursor 打开 [Preview 2 安装工具](https://github.com/Axiang-dev/oppo-pad-mini-linux/archive/refs/tags/opd2515-rootfs-preview2.zip)解压后的目录，发送下面这句话。

> 请按 AGENTS.md 和 OPD2515 安装指南帮我安装。先只读检查平板和分区，再准备与 Preview 2 匹配的文件。告诉我会写入哪里、怎么回退，等我确认后再写入平板，并带我完成首次启动。

只想检查平板时，可以说「请按 AGENTS.md 只读检查我的 OPD2515 能不能装 ArmadaOS」。

## 执行顺序

1. **检查**。确认用户已解锁 Bootloader、能进入 GBL/BDS 且 **Normal Boot** 可回 ColorOS。确认 Windows 能调用 ADB 和 Python 3.11 或更高版本。以已 root 的 ColorOS 连接平板，运行 `Inspect`。多台设备时用 `-Serial` 指定用户选择的一台。原厂布局或分区不符时停在[分区检查](first-install.zh-CN.md)。
2. **准备**。有适用于这台平板、与 Preview 2 匹配的现成安装包时，可复用。否则用 [Preview 2 的九个文件](opd2515-user-install.zh-CN.md#2-下载同一版的文件)运行 `Prepare -RootfsDirectory`。工具校验并合并分卷，取得配套启动文件，并从本机 ColorOS 提取固件、校准和蓝牙地址。提示中的 `OPD2515_PACKAGE_READY=` 后面是本机安装包目录，请妥善保管。
3. **展示计划**。运行 `Plan`，给用户看目标分区、镜像校验、EFI 入口、备份与恢复方式，以及覆盖旧 ArmadaOS 数据的影响。本次写入须由设备所有者确认。
4. **安装与开机**。用获批的 `PlanId` 执行 `Install`。等根镜像和 EFI 都通过校验，再请用户正常重启并从 BDS 选 `EFI/Armada/NativeArmadaLocal.efi`。需要扩大文件系统时，按[容量指南](storage.zh-CN.md)单独确认。

传输中断或 EFI 冲突时，先按[安装和恢复说明](opd2515-user-install.zh-CN.md#4-重装故障和回退)处理。自行构建和本地组装见[维护者说明](opd2515-install-preparation.md)。

## Agent 命令

在工具目录打开 Windows PowerShell。连接一台已授权的平板，先执行只读检查。

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\armada-agent.ps1 -Action Inspect
```

输入九个文件所在的目录。有现成匹配的本机安装包时，可直接查看计划。

```powershell
$rootfs = Read-Host '分卷所在目录'
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\armada-agent.ps1 -Action Prepare -RootfsDirectory $rootfs
```

输入准备步骤返回的安装包目录并查看计划。

```powershell
$package = Read-Host '本机安装包目录'
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\armada-agent.ps1 -Action Plan -PackageDirectory $package
```

设备所有者确认后，输入本次计划的 ID。设备、分区或安装包变化时，重新生成计划。

```powershell
$approvedPlan = Read-Host '已确认的 PlanId'
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\armada-agent.ps1 -Action Install -PackageDirectory $package -ApprovedPlan $approvedPlan
```
