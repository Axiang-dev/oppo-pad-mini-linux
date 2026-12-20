# OPPO Pad Mini 安装前准备

适用机型为 **OPD2515**。先备份平板上的个人数据，并确认有适用于这台设备的 ColorOS 恢复途径。Bootloader 解锁和重新分区可能清除平板数据。 [Android Bootloader 解锁说明](https://source.android.com/docs/core/architecture/bootloader/locking_unlocking)

## 1. 确认 Fastboot 和 BDS

准备好已解锁的 Bootloader、支持 EFI 启动的 GBL/BDS，以及能够进入桌面的已 root ColorOS。使用设备支持的解锁流程。电脑上需要 [Platform-Tools](https://developer.android.com/tools/releases/platform-tools) 和 Python 3.11 或更新版本。

已部署 GBL 时，关机后按住音量上键，再按电源键开机。出现 `Entering Boot Menu` 后松手，在菜单里选择 Fastboot 入口。用以下只读命令核对设备和环境，将示例中的设备编号替换为实际值。

```powershell
fastboot devices
$serial = '你的设备编号'
fastboot -s $serial getvar product
fastboot -s $serial getvar unlocked
```

同款设备的 GBL Fastboot 参考值是 `canoe`。它标识 Fastboot 环境，解锁状态单独查询。部分实现不提供 `unlocked` 变量，此时查阅设备支持的 Bootloader 状态查询方式。ColorOS 的锁定属性反映它收到的启动状态。BDS 的部分启动配置会改变 Android 的报告。先从 BDS 选 **Normal Boot**，确认能回 ColorOS，再开启 USB 调试并授权电脑。系统安装器使用已有的 GBL/BDS。 [同款设备的 GBL 菜单核验参考](https://github.com/GuangYiDing/OPPO-Pad-Mini-macOS-Release#4-如何进入-gbl-fastboot详细分步指南)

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

## 3. 选择安装路线

### ColorOS 与 ArmadaOS 双系统

1. 确认 BDS 的 **Normal Boot** 能回到 ColorOS，备份原有 Armada 数据及 EFI 文件。
2. 按[安装指南](opd2515-user-install.zh-CN.md)或 [AI Agent 指南](agent-install.zh-CN.md)准备本机安装包。确认写入计划后再安装。
3. 重启时在 BDS 选 `EFI/Armada/NativeArmadaLocal.efi` 进入 ArmadaOS。要切回 ColorOS，正常重启选 **Normal Boot**。
4. 安装包初始文件系统为 32 GiB。已有分区更大时，可以[选择系统容量](storage.zh-CN.md)。

### 单系统与日常只使用 ArmadaOS

**当前没有可用的纯 ArmadaOS 单系统安装路线。** 现有安装器从本机 ColorOS 读取固件、扬声器校准和蓝牙地址，借助 ColorOS 的存储与 ADB 完成写入。删除 ColorOS 后的安装和恢复流程尚未实现。

如果只是日常使用 ArmadaOS，建议保留双系统布局，开机时在 BDS 选择 ArmadaOS。这样仍可通过 Normal Boot 返回 ColorOS。
