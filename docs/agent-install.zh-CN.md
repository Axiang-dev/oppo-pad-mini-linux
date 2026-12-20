# 用 AI Agent 安装 ArmadaOS

在 Windows 上用 Codex、Claude Code 或 Cursor 打开已克隆的仓库，把下面一句发给 AI。

> 请按本仓库的 AGENTS.md 和 docs/agent-install.zh-CN.md 帮我安装 OPD2515 的 ArmadaOS。先只读检查设备和分区，再自动准备并校验安装文件。请展示写入计划，等我确认后再刷写，并带我完成 BDS 首次启动验证。

只想检查平板时，可以说「请按 AGENTS.md 只读检查我的平板能不能装 ArmadaOS」。

## 适用条件

先完成[首次安装前检查](first-install.zh-CN.md)。平板需已解锁，具备 GBL/BDS，且 `armada-esp` 和
`armada-root` 分别位于 `sda16` 和 `sda17`。在已 root 的 ColorOS 开启 USB 调试并授权。
`16.0.10.500` 是实测版本。预制分卷安装使用 Windows、`adb.exe` 和 Python 3.11 或更新版本。
已有匹配安装包时，Agent 直接进入检查和安装计划。

全原厂设备、分区缺失或根分区被改作其他系统时，本流程停在检查结果。需要单独确认建立
BDS 或恢复 Armada 分区的方案。

## Agent 执行顺序

1. **只读检查。** 运行 `Inspect`。检查设备型号、ADB 授权、root 权限、现有分区、
   容量、挂载状态和出厂蓝牙地址。存在多个设备时，请设备所有者选定序列号。
   预编译流程使用同版 Release 的 `NativeMulti.dtb`，下载后核对摘要。
2. **准备文件。** 有现成的 `NativeArmadaLocal` 安装包就复用。否则先从 [Rootfs Preview 1](https://github.com/Axiang-dev/oppo-pad-mini-linux/releases/tag/opd2515-rootfs-preview1) 准备分卷和校验清单，再运行
   `Prepare -RootfsDirectory`，自动核对、合并分卷，下载配套启动文件，再从目标 ColorOS
   采集 Wi-Fi、蓝牙和音频所需文件。保留日志中的 `OPD2515_PACKAGE_READY` 路径。
   需要本地组装时可使用 WSL，维护者也可用 `Prepare -BuildFromSource`。
3. **列出计划并等确认。** 运行 `Plan`。展示编好的镜像 SHA-256、目标分区和 EFI
   入口，并向设备所有者确认已有备份或明确同意丢弃旧 Armada 数据。若要保留原系统，
   先保存匹配的根镜像、EFI 及所需数据。BDS 的 Normal Boot 可回到 ColorOS，
   原 Armada 的内容要用匹配备份恢复。取得本次计划的明确授权后继续。
4. **安装并核对。** 用获批计划返回的 `PlanId` 运行 `Install`。脚本重新核对设备、
   分区和包的绑定，然后调用已在真机验证的 ADB 写入流程。等到根镜像和 EFI 的读回校验
   都通过，再请用户进入 BDS 选 `EFI/Armada/NativeArmadaLocal.efi`。确认能进桌面，
   然后检查触控、内置扬声器和联网。
5. **按需扩容。** 进入 ArmadaOS 后按[容量指南](storage.zh-CN.md)查看上限。安装授权只覆盖安装计划，扩容需要用户单独确认。

ADB 传输中断时，继续使用同一安装包。安装器会复用校验一致的分片。写入或读回失败时，
保留现场和日志，再定位失败阶段。EFI 存在不同内容时，先核对已有启动文件和恢复路径。

## Agent 命令

在仓库根目录打开 Windows PowerShell。只有一台已连接平板时可省略 `-Serial`。先做只读检查。

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\armada-agent.ps1 -Action Inspect
```

**选择一种准备方式。** 已有本机安装包可直接跳到下方的 `Plan`。

- **Windows 分卷安装。** 已有同版 [9 个下载文件](opd2515-user-install.zh-CN.md)时，选择它们的目录。首次安装请从 [Rootfs Preview 1](https://github.com/Axiang-dev/oppo-pad-mini-linux/releases/tag/opd2515-rootfs-preview1) 下载这 9 个文件。

```powershell
$rootfs = Read-Host '分卷所在目录'
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\armada-agent.ps1 -Action Prepare -RootfsDirectory $rootfs
```

- **可选的本地组装。** 没有分卷时，以下命令使用 x86-64 Ubuntu 24.04 WSL 在本机组装系统。它会自动下载公开的 5 个启动及适配附件。已下载全部附件时，可加 `-AssetsDirectory $assets` 指定本地目录。维护者可用 `-BuildFromSource` 重新编译，并用 `-LocalTemplate $template` 提供已核验的 DTB。

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\armada-agent.ps1 -Action Prepare
```

**查看写入计划。** 输入上一步 `OPD2515_PACKAGE_READY=` 后面的完整目录，确认平板、分区、镜像和恢复方式。未获同意时停在这里。

```powershell
$package = Read-Host '本机安装包目录'
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\armada-agent.ps1 -Action Plan -PackageDirectory $package
```

**正式写入。** `$package` 是已准备的安装包目录，`$approvedPlan` 是设备所有者刚确认的计划 ID。

```powershell
$approvedPlan = Read-Host '已确认的 PlanId'
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\armada-agent.ps1 -Action Install -PackageDirectory $package -ApprovedPlan $approvedPlan
```

计划和安装使用同一个设备、分区及安装包。它们发生变化时，重新检查并取得授权。
