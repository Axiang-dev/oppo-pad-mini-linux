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

同款设备的 GBL Fastboot 参考值是 `canoe`。它标识 Fastboot 环境，解锁状态单独查询。部分实现不提供 `unlocked` 变量，此时查阅设备支持的 Bootloader 状态查询方式。ColorOS 的锁定属性反映它收到的启动状态；BDS 的部分启动配置会改变 Android 的报告。先从 BDS 选 **Normal Boot**，确认能回 ColorOS，再开启 USB 调试并授权电脑。系统安装器使用已有的 GBL/BDS。 [同款设备的 GBL 菜单核验参考](https://github.com/GuangYiDing/OPPO-Pad-Mini-macOS-Release#4-如何进入-gbl-fastboot详细分步指南)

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

已有这两个 Armada 分区的平板可进入下一步。原厂盘、不同容量或已经装了其他系统的设备，先核对实际分区边界与可用空间，保留主 GPT 和备份 GPT、EFI 与用户数据的恢复材料。OPD2515 需要按本机布局计算边界，并确认 ColorOS 在调整后能正常启动。首次建分区还需要从原厂布局到恢复的完整实测。 [彩虹分区步骤参考](https://github.com/Osilvfe/caihong-linux-rootfs#1-create-or-verify-the-linux-partition)

## 3. 选择安装路线

- **保留 ColorOS 的双系统。** 已有上述布局时，进入[Windows 安装指南](opd2515-user-install.zh-CN.md)或[AI Agent 安装指南](agent-install.zh-CN.md)。安装后从 BDS 选择 ArmadaOS，`Normal Boot` 可回 ColorOS。
- **仅装 ArmadaOS。** 当前启动和安装器绑定 `armada-root`，固件和蓝牙地址也要从同一台平板的 ColorOS 采集。移除 ColorOS 后的启动、固件部署和原厂恢复仍待验证。需要日常只用 ArmadaOS 时，可以保留 ColorOS 并每次从 BDS 选择 ArmadaOS。
