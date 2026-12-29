# 用 AI Agent 安装 ArmadaOS

在 Windows 上用 Codex、Claude Code 或 Cursor 打开 [Preview 2 安装工具](https://github.com/Axiang-dev/oppo-pad-mini-linux/archive/refs/tags/opd2515-rootfs-preview2.zip)解压后的目录，发送下面这句话。

> 请按 AGENTS.md 和 OPD2515 安装指南帮我安装。先只读检查平板和分区，再准备与 Preview 2 匹配的文件。告诉我会写入哪里、怎么回退，等我确认后再写入平板，并带我完成首次启动。

只想检查平板时，可以说「请按 AGENTS.md 只读检查我的 OPD2515 能不能装 ArmadaOS」。

## 用仓库里的 Codex 技能

本仓库的 [install-opd2515-armada](../.agents/skills/install-opd2515-armada/SKILL.md) 是面向公开 Preview 2 的第一版。打开包含 `.agents/skills` 的仓库，识别到技能后输入「使用 `$install-opd2515-armada` 只读检查我的 OPD2515」或「使用 `$install-opd2515-armada` 帮我安装 Preview 2」。旧版标签压缩包本身没有新技能，助手会另行核验该标签的安装器。

[校验助手](../.agents/skills/install-opd2515-armada/scripts/preview2.py) 默认只读电脑文件，校验 13 个工具文件和选定目录的 9 个镜像文件。准备安装时可复用已有分卷，仅补缺少的文件。已有文件校验失败时停止。机主仍需在平板上授权 USB 调试、核对备份和写入计划、从 BDS 选启动项。这一版没有自动分区或保留数据升级功能，技能的全程真机安装仍待测试。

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
