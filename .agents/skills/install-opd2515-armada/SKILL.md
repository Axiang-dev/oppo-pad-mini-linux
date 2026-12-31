---
name: install-opd2515-armada
description: 在 Windows 上一句话检查或安装 OPPO Pad Mini（OPD2515）ArmadaOS 双系统。可从原厂机引导至同款 macOS 项目的 GBL/BDS 与分区准备教程，可选择游戏存储容量及按需管理员串口登录，核验并准备公开 Preview 2，展示覆盖计划，机主确认后安装及核对首启。不做自动分区、增量升级或开发内核试刷。
---

# 给 OPPO Pad Mini 安装 ArmadaOS

用机主的语言沟通。由助手运行本技能的 [安装入口](scripts/install.py)，无需机主手敲命令、拼分卷、装 WSL 或复制设备固件。**公开 Preview 2 使用 #184**。如用户要 #203、上游 testing 或保留旧 Linux 应用和存档，不执行全量安装，说明需要匹配的开发包或迁移方案。规划前告知 Preview 2 仍有旧版 /usr 临时覆盖问题，安装 RPM 后重启可能丢失软件。不要把上游 OCI 直接写到平板。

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

## 把游戏存储和运行内存分开

“给 Linux 分配 100 多 G”通常指平板存储。不要调整 RAM、交换文件或 GPT。机主明确要求修改运行内存时先弄清需求。原厂机在准备分区前先说清希望为 Linux 留多少空间。已有分区按 `armada-root` 的实测容量给建议。

| 机主提供的版本 | 双系统建议起点 | 更偏向游戏时可参考 |
| --- | ---: | ---: |
| 8+256 | 96 GiB | 128 GiB |
| 12+256 | 96 GiB | 128 GiB |
| 12+512 | 192 GiB | 256 GiB |

这些是 Linux 文件系统**总容量**的经验建议，系统、交换文件和游戏共同使用。型号标签只用于推荐。分区已划好、全部专给 Linux 时，优先说明 `max` 可用满现有分区。选择较小值不会把差额还给 ColorOS。提供不超过上限的推荐值、自定义整数 GiB（至少 32）、`max` 或保持 32。超出上限时停在说明，不擅自换成别的数值。机主已有明确选择时沿用。

## 生成新计划

已知配置时给 `inspect` 加 `--variant 8+256`、`--variant 12+256` 或 `--variant 12+512`，只影响建议。未确定容量时先展示上述选项。将 `$size` 设为机主选择的值。给游戏平板保留按需串口管理菜单，并在计划里说明使用方法。若机主不需要，省略 `--usb-login`。

```powershell
python.exe @common plan @target --fetch --size $size --usb-login
```

`plan` 会重新检查，按需补齐 4 个分卷、5 个校验及版本文件和 5 个配套附件，采集本机无线固件、扬声器校准与蓝牙地址。记录 `OPD2515_PACKAGE_READY=` 后的完整路径为 `$package`。可传 `--parts` 复用已有分卷目录。已有同机可信安装包时用 `plan @target --package $package` 跳过准备。离线时去掉所有 `--fetch`，通过 `$target` 传入 `--tools` 指定同版工具根目录，新计划另加 `--parts` 和 `--assets`。缺件、校验不符或 EFI 冲突时停止，保留现场。

[个性化助手](scripts/options.py) 只修改刚生成的本机适配包，绑定容量、服务和菜单到校验清单。不会改 GitHub 镜像或已有包。准备时从本机 ColorOS 取得 WCN7750 固件、蓝牙固件及地址、QUP、触控、GPU、音频 DSP 和本机扬声器校准，写入阶段先验证基础镜像，再将本机文件和选项写入根分区、重挂校验，最后写入 EFI 及五个 Radio 文件。全程使用 ColorOS ADB，无需先开 Linux 串口。

旧包要更改设置需用原分卷重新准备新包。离线时使用带 assets 的独立 Skill 或完整仓库。计划要展示 `FIRST_BOOT_EXT4` 与 `USB_LOGIN`，包含机主选择的首次扩容需单独说清并取得同意。手动启动 USB 登录不授予免密 root。

## 只写机主确认的计划

看到 `AWAITING_OWNER_APPROVAL` 后，向机主展示完整 PlanId、机型、32 GiB 根镜像 SHA-256、分区上限、首启扩容目标和串口选项。首启扩容只在 32 GiB 初始文件系统上执行。**sda17 上原 Linux 的应用、游戏和存档都会丢失，即使分区更大也一样**。sda16 只添加配套 EFI 文件。Normal Boot 只能回 ColorOS，恢复旧 Linux 需要原根镜像和 EFI 备份。确认机主已有备份或明确舍弃旧数据，并获得针对本次计划的写入授权。仅检查、授权 USB、启动安装任务或上一次同意均不能代替本次确认。

在单独一步将 `$planId` 设为机主已批准的完整编号。命令会重新检查、重算计划并比对编号。有任何变化或中断后批准范围不清时重新展示并确认。

```powershell
python.exe @common install @target --package $package --approved-plan $planId
```

保持供电和接线。只在退出码为零且收到 `ARMADA_ROOT_INSTALL_VERIFIED`、`ARMADA_PRIVATE_FIRMWARE_VERIFIED` 和 `ARMADA_ESP_INSTALL_VERIFIED` 后报告三项读回通过。中途失败不要自动重试或改用裸写，留在 ColorOS，按[故障与回退](https://github.com/Axiang-dev/oppo-pad-mini-linux/blob/main/docs/opd2515-user-install.zh-CN.md#4-重装故障和回退)处理。

## 首次启动与维护

请机主正常重启，BDS 选 `EFI/Armada/NativeArmadaLocal.efi`，失败选 **Normal Boot**。不使用其他机型的 OpenABL 或掌机安装器。按以下项目逐项记录结果。

1. 确认桌面、触控、声音、Wi-Fi、蓝牙和 USB。检测到设备、服务在运行、实际能使用要分别说明。检查硬件时要用本机的安装包。不要跨设备复用本机文件或让机主发出蓝牙地址。
2. 选了容量时用 `systemctl status opd2515-grow.service`、`df -h /` 和 `sudo python3 -I /etc/opd2515/grow-armada.py` 核对。只读脚本报告文件系统和分区各自的总容量。服务失败时查看 `journalctl -b -u opd2515-grow.service`，保留现场，不重新分区。以后再手动扩容需单独确认。
3. 保留管理员调试的安装包在应用菜单搜索「Armada USB 串口登录」。先改掉出厂密码，用可信电脑直连，机主在平板授权，再从电脑实际枚举的串口用普通用户登录，需要管理时用 `sudo`。不要求机主在聊天里发密码。等待用户名约 5 分钟，操作完输入 `exit` 完整退出。没有自动免密登录。原 #203 诊断入口已提供管理员 Shell 时不启动第二个登录服务。
4. Preview 2 的旧启动脚本仍临时覆盖整个 `/usr`。先说明 RPM 重启后可能消失，再用 `findmnt -T /usr/bin` 核对。自选容量和串口功能没有替换旧内核。旧包首启成功不能当作新版整机验证。
