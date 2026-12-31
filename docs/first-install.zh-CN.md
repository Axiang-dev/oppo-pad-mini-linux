# 安装 ArmadaOS 前的引导与分区检查

适用机型为 **OPD2515**。先备份平板上的个人数据，并确认有适用于这台设备的 ColorOS 恢复途径。Bootloader 解锁和重新分区可能清除平板数据。 [Android Bootloader 解锁说明](https://source.android.com/docs/core/architecture/bootloader/locking_unlocking)

Preview 2 的安装器使用已有的 GBL/BDS 和双系统分区。若设备仍是原厂布局，先确认本机的 GBL 与分区准备方案，再进入安装流程。解锁和分区调整属于安装器之外的操作。

## 1. 确认 Fastboot 和 BDS

原厂机请先参考同款 macOS 项目的 [GBL/BDS 部署、解锁与 Root 指南](https://github.com/GuangYiDing/OPPO-Pad-Mini-macOS-Release/blob/main/docs/UNLOCK_AND_ROOT_GUIDE.md)，确认固件版本、备份与恢复条件。完成后需要已解锁的 Bootloader、支持 EFI 启动的 GBL/BDS 和能进入桌面的已 root ColorOS。电脑上需要 [Platform-Tools](https://developer.android.com/tools/releases/platform-tools) 和 Python 3.11 或更新版本。

已部署 GBL 时，关机后按住音量上键，再按电源键开机。出现 `Entering Boot Menu` 后松手，在菜单里选择 Fastboot 入口。用以下只读命令核对设备和环境，将示例中的设备编号替换为实际值。

```powershell
fastboot devices
$serial = '你的设备编号'
fastboot -s $serial getvar product
```

同款设备在 GBL Fastboot 中的 `product` 参考值是 `canoe`。这个值无法单独判断是否进入了 GBL。按[同款教程第 1 步](https://github.com/GuangYiDing/OPPO-Pad-Mini-macOS-Release/blob/main/docs/FIRST_TIME_INSTALL.md)分别核对解锁状态与 GBL 菜单，勿仅凭 Fastboot 返回的产品名判断。随后在 BDS 选 **Normal Boot**，确认能回 ColorOS，再开启 USB 调试并授权电脑。 [同款设备的 GBL 菜单参考](https://github.com/GuangYiDing/OPPO-Pad-Mini-macOS-Release#4-如何进入-gbl-fastboot详细分步指南)

## 2. 核对双系统分区

在 ColorOS 检查机型、系统版本、root 权限和现有分区。

```powershell
adb devices
$serial = '你的设备编号'
adb -s $serial shell getprop ro.product.model
adb -s $serial shell getprop ro.build.display.id
adb -s $serial shell su -c id
adb -s $serial shell ls -l /dev/block/by-name/userdata /dev/block/by-name/armada-esp /dev/block/by-name/armada-root
```

`16.0.10.500` 是真机验证记录。安装器根据实际机型、分区和可读取的固件判断是否能继续。

| 分区 | 已验证的 Armada 布局 |
| --- | --- |
| `userdata` | 保留给 ColorOS，用于安装时临时存放镜像分片。 |
| `armada-esp` | `/dev/block/sda16`，512 MiB，FAT32，包含 `EFI` 目录。 |
| `armada-root` | `/dev/block/sda17`，至少 32 GiB，用于 ArmadaOS 的 ext4 根镜像。 |

已有上述布局时，可以继续安装。若仍是原厂布局、容量不足或分区已被其他系统使用，请停在这里。安装工具只使用已有分区，不创建或移动分区。请勿套用其他平板的扇区编号。

### 原厂布局的分区参考

同款 OPD2515 的 macOS 项目记录了在已 Root 的 ColorOS 下备份 GPT、缩小 userdata 的 F2FS，再调整分区表的过程。可参考它的操作环境和顺序。 [同款设备的分区教程](https://github.com/GuangYiDing/OPPO-Pad-Mini-macOS-Release/blob/main/docs/FIRST_TIME_INSTALL.md#第-2-步备份-gpt无损缩小-userdata-并划出-p16-unixnu)

请以本页表格为准准备 ArmadaOS 分区，并按本机实际容量计算边界。参考教程中的 unixnu 分区名、分区顺序和扇区编号属于 macOS 布局。准备好后，回到本页核对分区，再运行 Windows 安装器。

## 3. 选择安装路线

### ColorOS 与 ArmadaOS 双系统

1. 确认 BDS 的 **Normal Boot** 能回到 ColorOS，备份原有 Armada 数据及 EFI 文件。
2. 按[安装指南](opd2515-user-install.zh-CN.md)或 [AI Agent 指南](agent-install.zh-CN.md)准备本机安装包。确认写入计划后再安装。
3. 重启时在 BDS 选 `EFI/Armada/NativeArmadaLocal.efi` 进入 ArmadaOS。要切回 ColorOS，正常重启选 **Normal Boot**。
4. 安装包初始文件系统为 32 GiB。已有分区更大时，可以[选择系统容量](storage.zh-CN.md)。

### 日常只使用 ArmadaOS

日常开机在 BDS 选 ArmadaOS 即可。保留 ColorOS 用于固件采集、安装和恢复。当前版本的安装和恢复流程适用于保留 ColorOS 的双系统，暂未提供移除 ColorOS 的安装方式。
