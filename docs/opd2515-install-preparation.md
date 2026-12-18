# OPD2515 本地安装包构建

使用 Linux 或 WSL。平板需要运行已取得 root 权限的 ColorOS，已开启 USB 调试，
并授权当前电脑。此步骤只读访问平板。平板必须是 OPD2515。

查看 `adb devices` 获得设备编号。准备锁定的 OCI 缓存、原始 OCI 配置、已校验的
#184 启动包、Fcitx RPM 缓存和监视器插件。各输入格式见[构建基线](../armada/OPD2515-BASELINE.md)。

## 从源码生成启动包和根镜像

如果要重建启动包，准备[锁定的内核源码归档](https://github.com/Axiang-dev/oppo-pad-mini-linux-kernel/archive/970684e50fa7b50a3f801163c8a18fb595e85c54.tar.gz)、
[EDK II 的 MdePkg/Include](https://github.com/tianocore/edk2/tree/46548b1adac82211d8d11da12dd914f41e7aa775/MdePkg/Include)、
以及现有 Armada EFI 布局的 `NativeMulti.dtb`。这个 DTB 是现有 BDS 入口使用的内存布局模板，
构建会检查它的哈希。OCI、RPM 和监视器输入与下文相同。构建机需要 Linux 内核的 ARM64
交叉编译工具、`dtc`、Clang、LLD，以及[运行库的构建依赖](../armada/early-boot/README.md)。

```sh
sudo bash armada/build-opd2515-from-source.sh \
  ADB_SERIAL OCI_CACHE RAW_CONFIG KERNEL_ARCHIVE EDK2_INCLUDE NATIVE_MULTI_DTB \
  RPM_CACHE MONITOR_ASSETS NEW_WORK NEW_OUTPUT
```

脚本核对内核源码树，从当前 ColorOS 读取固件、蓝牙地址、扬声器 ACDB 和 Armada 根分区标识，
在本机生成扬声器配置、驱动模块、initramfs、EFI 和根镜像。支持已验证的
ColorOS 16.0.10.500 校准文件。输出包含 `NativeGh184Runtime.efi`、
`NativeGh184Runtime.img`、`NativeMulti.dtb`、`armada-root.ext4`、本机的
`armada-root-partuuid` 和校验清单。USB 串口的 root 调试 shell 默认关闭。
本次构建生成一组专用的根分区 UUID，启动文件和根镜像需要配套使用。
工作目录和输出包含从用户设备取得的数据，应保留在本机。

## 使用已验证的启动包

```sh
sudo bash armada/prepare-opd2515-install.sh \
  ADB_SERIAL OCI_CACHE RAW_CONFIG VERIFIED_BOOT RPM_CACHE MONITOR_ASSETS \
  PRIVATE_INPUTS NEW_WORK NEW_OUTPUT
```

WSL 可通过 `OPD2515_ADB` 指定 Windows 版 ADB。请在 Linux 文件系统上创建工作目录。
`PRIVATE_INPUTS`、`NEW_WORK` 和 `NEW_OUTPUT` 是三个新的路径，父目录应当仅供本机用户访问。

安装准备脚本会从目标机读取 GPU、触控、Wi-Fi、蓝牙、QUP 和音频 DSP 文件，以及 ColorOS
保存的本机蓝牙地址。每份固件都在设备端计算 SHA-256，再与电脑接收的数据比对。
对已编入验证版启动镜像的无线和 QUP 文件，构建还会检查本机文件是否与启动输入匹配。
只支持能读取这些文件的固件版本和布局。输出的镜像和采集目录都应留在本地。

按本节构建时需提供本地验证过的启动包。[早期启动组装配方](../armada/early-boot/README.md)也可以分阶段验证各构建产物。
已有 BDS 双启动布局的设备才能使用对应启动文件。如果需要新建分区或安装 BDS，
应先按该设备的恢复文档准备，下面的写入工具只负责已有的 Armada 根分区。

## 校验并安装

在 Linux 上进入刚生成的安装包目录，生成可续传的传输文件。

```sh
gzip -1 -k armada-root.ext4
sha256sum armada-root.ext4.gz > armada-root.ext4.gz.sha256
```

在 Windows PowerShell 运行安装脚本时传入设备编号、包目录和本次采集的蓝牙地址文件。
首次运行只检查设备、地址、分区和暂存空间。

```powershell
powershell.exe -NoProfile -File .\scripts\install-opd2515-rootfs.ps1 `
    -Serial ADB_SERIAL -PackageDirectory PACKAGE_DIRECTORY `
    -BluetoothAddressFile PRIVATE_INPUTS\bluetooth-address
```
确认要覆盖该设备的 `armada-root` 后，
再次执行并加上 `-Write`。脚本逐片校验 ADB 传输，只写 `armada-root`，写完从平板
读回完整镜像并校验，再运行 ext4 检查。Runtime 包还会检查实际目标分区的 GPT 标识是否
与本机生成的 `armada-root-partuuid` 一致。设备应已具有与镜像匹配的 EFI 和 BDS 入口。

## EFI 与启动包发布

同机型 macOS 项目的[源码构建说明](https://github.com/GuangYiDing/OPPO-Pad-Mini-macOS-Release/blob/v0.2.2/docs/BUILD_FROM_SOURCE.md)
和[双启动说明](https://github.com/GuangYiDing/OPPO-Pad-Mini-macOS-Release/blob/v0.2.2/docs/DUALBOOT_GUIDE.md)
提供了一个布局参考。它固定启动项目提交、由用户本机读取固件，并为已验证入口保留回退选择。

ArmadaOS 的候选包沿用现有 BDS。为 Linux 单独生成并校验 EFI 与内核启动负载，
保留已验证入口，然后通过新入口验证冷启动和回退。macOS 的 DarwinBoot、UniXNU
二进制和分区操作属于该项目自己的启动路径。我们的测试机已经使用独立的
`armada-esp` 和 `armada-root`，公开构建和根分区安装脚本均不修改 GPT。

从源码生成的启动包和根镜像已配套刷入一台 OPD2515，根分区完整读回通过。
Runtime 入口通过拔线冷启动和 ColorOS 往返测试。刷入时保留了原回退入口。
默认关闭调试 shell 的 Public 候选也通过拔线冷启动，桌面检查确认两项 USB
串口服务均为 `masked-runtime`。
源码预览面向已经配置好 BDS 和 Armada 分区的 OPD2515。预览包提供构建和根分区写入脚本，
包含设备数据的启动负载和根镜像由使用者在本机生成。
详见[部署与发布清单](armada-deployment-checklist.zh-CN.md)。
