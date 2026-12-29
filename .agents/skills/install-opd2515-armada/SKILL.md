---
name: install-opd2515-armada
description: 在 Windows 上为 OPPO Pad Mini（OPD2515）只读检查双系统条件，或用已发布的 ArmadaOS Preview 2 准备文件、展示覆盖计划、经机主确认后安装并引导首启。适用于已有 GBL/BDS 和 Armada 分区的平板。不用于增量升级、开发内核试刷、解锁或分区。
---

# 给 OPPO Pad Mini 安装 ArmadaOS

由助手在 Windows 上操作，用户只需处理平板授权、备份决定、写入确认和 BDS 选项。用用户的语言汇报。用户只要检查时，完成第一步就停。若已知分区不符合要求，下载前就停。用户要求保留应用、游戏或存档时，先核对它们的存放位置。若位于 Armada 根分区或位置不明，停在检查结果，说明覆盖风险并另议迁移。

## 1. 只读检查

- 核对已解锁 Bootloader、能进 GBL/BDS、选 **Normal Boot** 能回已 root 的 ColorOS。让用户保持桌面和 USB 数据线直连，允许 USB 调试。用 `adb devices` 确认状态为 `device`，多台时由机主选定。始终用同一台的 `$serial`，不要猜第一台。需要 Windows PowerShell、`adb.exe` 和 Python 3.11 或更新版本。
- 使用[匹配的 Windows 安装工具](https://github.com/Axiang-dev/oppo-pad-mini-linux/archive/refs/tags/opd2515-rootfs-preview2.zip)。优先复用可信的标签解压目录，缺少时将官方 ZIP 解到新的本地目录。若用户禁止下载且本地无匹配工具，报告缺项。阅读此版本的 `AGENTS.md` 和 `docs/first-install.zh-CN.md`。**不要把 main 或开发分支的工具配给 Preview 2。**
- `$tools` 是含 `scripts/armada-agent.ps1` 的标签目录，`$check` 指向本技能的 [scripts/preview2.py](scripts/preview2.py)。它只检查电脑文件，只有指定 `--parts` 和 `--fetch` 才下载缺失分卷和清单。下列命令按阶段执行，每次都检查退出码和预期结果，任一失败即停止该路径。跨终端调用时重建变量。

```powershell
python.exe -I -B $check --tools $tools
if ($LASTEXITCODE -ne 0) { throw 'Preview 2 tool mismatch' }
$agent = Join-Path $tools 'scripts/armada-agent.ps1'
$invoke = @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', $agent, '-Serial', $serial)
powershell.exe @invoke -Action Inspect
```

要求 `PREVIEW2_TOOLS_VERIFIED` 和 `Stage=INSPECTED`。核对 OPD2515、`armada-esp` 在 `/dev/block/sda16`（512 MiB）、`armada-root` 在 `/dev/block/sda17`（至少 32 GiB）。记录本次系统版本、容量和分区 UUID，留在本机。原厂布局、`unixnu`、分区被其他系统占用或状态不明时，仅报告缺项。不要改名、重新分区、刷引导、切槽或删除 EFI。

## 2. 准备匹配的文件

如果机主已有这台平板同一分区上由 Preview 2 生成的可信完整安装包，核对来源和目录后可直接进入计划。不要使用其他设备的固件包。新安装优先复用已有下载目录 `$parts`，或在用户指定的磁盘上选新的私有目录。

- 根镜像目录应含 4 个分卷、3 份校验文件和 2 份版本清单。分卷共约 6.71 GiB，合并与本机文件另留约 8 GiB。
- 另有 5 个启动和适配附件，清单见标签内的 `armada/opd2515-release-assets.json`。若用户只允许本地文件，去掉 `--fetch`，确认这 5 个附件所在目录并给 `Prepare` 加 `-AssetsDirectory $assets`，避免工具联网。

```powershell
python.exe -I -B $check --tools $tools --parts $parts --fetch
if ($LASTEXITCODE -ne 0) { throw 'Preview 2 file check failed' }
powershell.exe @invoke -Action Prepare -RootfsDirectory $parts
```

看到 `PREVIEW2_PARTS_VERIFIED` 才进入 `Prepare`。它会核对并合并镜像、获取配套的启动文件、采集本机无线固件、扬声器校准和蓝牙地址。将成功输出 `OPD2515_PACKAGE_READY=` 之后的完整路径作为 `$package`。不要手动解压分卷或使用 WSL 重做根镜像。安装包、设备标识和日志留在本地。

## 3. 展示计划，等待机主确认

```powershell
powershell.exe @invoke -Action Plan -PackageDirectory $package
```

需要 `ARMADA_ESP_PREFLIGHT_VERIFIED`、`Checks passed` 和末尾 JSON 的 `Stage=AWAITING_OWNER_APPROVAL`。核对机型、设备、包目录、分区 UUID 和目标路径与检查一致。公开 Preview 2 的 `RootBytes` 应为 `34359738368`，`RootImageSha256` 应为 `df646774459da00f4e267c356fa3f457dd46c8148b6fb83a1d771f7d82ee6c28`。发现冲突或差异就停，不清理旧文件。

向机主展示此次 `PlanId`、机型、镜像大小和 SHA-256、两个分区及操作。说明 sda17 的原 Armada 文件系统会被覆盖，即使分区超过 32 GiB 也会失去旧数据。sda16 的 `EFI/Armada` 将加入配套文件，保留其他入口。**Normal Boot 只能回 ColorOS**，恢复旧 Linux 需要配套的根镜像和 EFI 备份。确认已有可用备份或机主明确接受舍弃原数据，再取得对此计划的明确写入确认。获取计划、授权 USB 调试、以往允许刷机均不代表批准本次覆盖。

## 4. 仅执行已确认的计划

将 `$planId` 设为刚才机主明确确认的完整 `PlanId`。若会话中断致批准范围不明，或设备、系统版本、分区、安装包变化，重新计划并确认。不要把上一步和写入命令连在一起。

```powershell
powershell.exe @invoke -Action Install -PackageDirectory $package -ApprovedPlan $planId
```

保持接线和供电。失败时保留阶段和错误，停在 ColorOS，检查同版 `docs/opd2515-user-install.zh-CN.md` 的恢复说明。不要盲目重试、改用裸写或删除冲突文件。确认退出码为零且有 `ARMADA_ROOT_INSTALL_VERIFIED`、`ARMADA_PRIVATE_FIRMWARE_VERIFIED` 和 `ARMADA_ESP_INSTALL_VERIFIED`，分别汇报根镜像、固件和 EFI 读回情况。

请机主正常重启，BDS 选 `EFI/Armada/NativeArmadaLocal.efi`。单独确认可见桌面、触控、Wi-Fi、蓝牙、声音和 USB。进不去时选 **Normal Boot**。只把实际通过的项目记为成功。扩容属于另一项操作，先核对文件系统与现有分区容量，另行确认。
