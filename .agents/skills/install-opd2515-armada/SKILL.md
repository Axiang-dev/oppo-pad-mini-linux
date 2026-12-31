---
name: install-opd2515-armada
description: 在 Windows 上一句话检查或安装 OPPO Pad Mini（OPD2515）ArmadaOS 双系统。可从原厂机引导至同款 macOS 项目的 GBL/BDS 与分区准备教程，自动核验并准备公开 Preview 2，展示覆盖计划，机主确认后安装及核对首启。不做自动分区、增量升级或开发内核试刷。
---

# 给 OPPO Pad Mini 安装 ArmadaOS

用机主的语言沟通。由助手运行本技能的 [安装入口](scripts/install.py)，无需机主手敲命令、拼分卷、装 WSL 或复制设备固件。**公开 Preview 2 使用 #184**。如用户要 #203、上游 testing 或保留旧 Linux 应用和存档，不执行全量安装，说明需要匹配的开发包或迁移方案。不要把上游 OCI 直接写到平板。

## 先判断从哪里开始

- 原厂机或进不了 BDS 时，给出同款 macOS 项目的 [GBL 部署、解锁和 Root 教程](https://github.com/GuangYiDing/OPPO-Pad-Mini-macOS-Release/blob/main/docs/UNLOCK_AND_ROOT_GUIDE.md)。提示先备份个人数据，确认可恢复 ColorOS。机主完成准备后，确认已解锁，能进 GBL/BDS 并选 **Normal Boot** 回到已 root 的 ColorOS。不要替机主降级、刷引导或切槽。
- 分区未准备时，指向[同款分区教程第 2 步](https://github.com/GuangYiDing/OPPO-Pad-Mini-macOS-Release/blob/main/docs/FIRST_TIME_INSTALL.md#第-2-步备份-gpt无损缩小-userdata-并划出-p16-unixnu)及[Armada 布局表](https://github.com/Axiang-dev/oppo-pad-mini-linux/blob/main/docs/first-install.zh-CN.md)。只参考备份、操作环境和顺序。教程中的 `unixnu`、扇区、初始化和 macOS 写入命令不适用于 Armada。不可改 GPT、格式化、改名或清理旧 EFI。机主准备好后重新检查。
- 要求 Windows、Python 3.11+、PowerShell、可用的 `adb.exe`。在 ColorOS 桌面直连电脑并允许 USB 调试。用 `adb devices` 筛选 `device` 状态。多台设备请机主指定，始终绑定同一台。设备编号、安装包及日志留在本机。

## 一句话运行

把 `$runner` 设为本技能内 `scripts/install.py` 的绝对路径，`$serial` 设为选定设备编号。`$cache` 选本机私有工作目录，优先复用已有缓存。至少预留约 15 GiB，另给系统盘的配套附件留空间。跨终端重建变量，每步检查退出码。无需主动下载整个源码树。

```powershell
$common = @('-I', '-B', $runner)
$target = @('--serial', $serial, '--cache', $cache)
python.exe @common inspect @target --fetch
```

`inspect` 只读平板，`--fetch` 此时最多下载固定提交的小型安装工具，按摘要仅取 13 个文件。要求 `INSPECTED`、OPD2515、`armada-esp` 在 sda16（512 MiB）及 `armada-root` 在 sda17（至少 32 GiB）。失败时核对授权、Root 和布局，暂停下载与安装。只想检查就停在这里。

```powershell
python.exe @common plan @target --fetch
```

`plan` 会重新检查，按需补齐 4 个分卷、5 个校验及版本文件和 5 个配套附件，采集本机无线固件、扬声器校准与蓝牙地址。记录 `OPD2515_PACKAGE_READY=` 后的完整路径为 `$package`。可传 `--parts` 复用已有分卷目录。已有同机可信安装包时用 `plan @target --package $package` 跳过准备。离线时去掉所有 `--fetch`，通过 `$target` 传入 `--tools` 指定同版工具根目录，新计划另加 `--parts` 和 `--assets`。缺件、校验不符或 EFI 冲突时停止，保留现场。

## 只写机主确认的计划

看到 `AWAITING_OWNER_APPROVAL` 后，向机主展示完整 PlanId、机型、32 GiB 根镜像 SHA-256、两个分区及操作。**sda17 上原 Linux 的应用、游戏和存档都会丢失，即使分区更大也一样**。sda16 只添加配套 EFI 文件。Normal Boot 只能回 ColorOS，恢复旧 Linux 需要原根镜像和 EFI 备份。确认机主已有备份或明确舍弃旧数据，并获得针对本次计划的写入授权。仅检查、授权 USB、启动安装任务或上一次同意均不能代替本次确认。

在单独一步将 `$planId` 设为机主已批准的完整编号。命令会重新检查、重算计划并比对编号。有任何变化或中断后批准范围不清时重新展示并确认。

```powershell
python.exe @common install @target --package $package --approved-plan $planId
```

保持供电和接线。只在退出码为零且收到 `ARMADA_ROOT_INSTALL_VERIFIED`、`ARMADA_PRIVATE_FIRMWARE_VERIFIED` 和 `ARMADA_ESP_INSTALL_VERIFIED` 后报告三项读回通过。中途失败不要自动重试或改用裸写，留在 ColorOS，按[故障与回退](https://github.com/Axiang-dev/oppo-pad-mini-linux/blob/main/docs/opd2515-user-install.zh-CN.md#4-重装故障和回退)处理。

请机主正常重启，BDS 选 `EFI/Armada/NativeArmadaLocal.efi`。单独确认能看到桌面、触控、Wi-Fi、蓝牙、声音和 USB。启动失败选择 **Normal Boot**。只记录实际结果，扩容另行检查容量并确认。
