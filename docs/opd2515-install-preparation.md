# OPD2515 安装包构建

已有配套系统分卷或本机安装包时，直接按[Windows 安装指南](opd2515-user-install.zh-CN.md)操作，无需 WSL。

在本机从源码构建需要 Linux 或 WSL。平板需运行已 root 的 ColorOS，并打开 USB 调试、授权当前电脑。采集步骤只读访问 OPD2515。

查看 `adb devices` 获得设备编号。首次构建可以由脚本下载锁定的公开构建输入。
已有缓存或已校验的 #184 启动包时，可按下文复用。各输入格式见
[构建基线](../armada/OPD2515-BASELINE.md)。

## 在 GitHub Actions 构建通用根镜像

[ArmadaOS rootfs 工作流](../.github/workflows/armada-rootfs.yml)在 ARM64 runner 上把锁定的
ArmadaOS 底包、预编译设备适配和输入法 RPM 组装成 32 GiB 的 `armada-root` ext4 镜像。
构建校验文件系统、分卷、合并后的 gzip 文件及解压镜像。分卷按文件名顺序合并后得到
`armada-root.ext4.gz`，与现有安装器的传输格式一致。

测试分支的工作流在运行摘要里记录文件大小、SHA-256 和文件系统 UUID。第一个通过的
[Actions 构建](https://github.com/Axiang-dev/oppo-pad-mini-linux/actions/runs/50661835795)
耗时约 9 分钟，得到四卷共约 6.71 GiB 的候选附件。此次运行保留校验记录。

正式准备版本时，由维护者从 `main` 手动运行[发行草稿工作流](../.github/workflows/armada-release-draft.yml)。
工作流一次生成 rootfs 分卷，将同版启动文件、分卷与校验文件一起上传到 Release 草稿，再核对 GitHub
给出的附件摘要。公开前处理上游镜像中各组件的再分发条件。

持有同一次构建的分卷、`SHA256SUMS`、`armada-root.ext4.sha256`、
`armada-root.ext4.gz.sha256`、`opd2515-build.lock.json` 和 `opd2515-release-assets.json` 时，
可通过 [Agent 安装入口](agent-install.zh-CN.md)的 `Prepare -RootfsDirectory` 在 Windows 上准备。
Agent 合并分卷、核验镜像，从该平板的 ColorOS 采集固件、校准与蓝牙地址。获准刷入后，它先读回
验证通用镜像，再把设备文件写进根分区，卸载重挂核对后部署 EFI。下载端使用 Windows、ADB 和 Python。
该候选尚未走完真机刷写链路。

## 从源码生成启动包和根镜像

这一节用于维护者构建。需要在 Windows 自动准备本机构建环境时，在项目目录运行
`powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\install-opd2515-interactive.ps1 -PrepareFromSource`。
它使用 x86-64 Ubuntu 24.04 WSL。用户持有配套安装包时直接使用 `Install-Armada.cmd`。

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

首次构建可安装 `skopeo`，将 `OCI_CACHE` 与 `RAW_CONFIG` 都传 `-`。
脚本会从 Armada 的 GHCR 下载锁定镜像到 `NEW_WORK/oci-download`，校验后在本机展开。
已有缓存可继续传原来的两个路径。也可以先把上游镜像下载到计划重复使用的目录：

```sh
bash armada/fetch-opd2515-oci.sh NEW_OCI_CACHE
```

再把 `NEW_OCI_CACHE` 和其中的 `config.json` 作为构建参数。

`KERNEL_ARCHIVE` 和 `EDK2_INCLUDE` 也可以各自传 `-`，由脚本从 GitHub 下载固定版本。
`NATIVE_MULTI_DTB` 传 `-` 时，采集器从目标平板只读挂载现有的 Armada EFI 分区，
提取并核对 `NativeMulti.dtb`。如果该文件尚未安装，需提供已验证的本地模板。
保留本地路径可以复用已下载的内核和头文件。`RPM_CACHE` 传 `-` 时会下载并校验
锁定的 Fedora 44 输入法包。`MONITOR_ASSETS` 传 `-` 时，会下载并校验开发包，
再使用锁定版 ArmadaOS 的运行库交叉编译 Adreno 监视器插件。
x86-64 Ubuntu 或 WSL 需要 `curl`、`libarchive-tools`、`g++-aarch64-linux-gnu`
和提供 `qemu-aarch64-static` 的包。原生 ARM64 可直接使用 `g++`。

```sh
sudo bash armada/build-opd2515-from-source.sh \
  ADB_SERIAL - - - - - - - NEW_WORK NEW_OUTPUT
```

脚本核对内核源码树，从当前 ColorOS 读取固件、蓝牙地址、扬声器 ACDB 和 Armada 根分区标识，
在本机生成扬声器配置、驱动模块、initramfs、EFI 和根镜像。支持已验证的
ColorOS 16.0.10.500 校准文件。输出包含本次构建生成的 `NativeArmada….efi`、
`NativeArmada….img`、`NativeMulti.dtb`、`armada-root.ext4`、本机的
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

## 预构建根文件系统底包

维护者可以从锁定的 OCI 基础镜像生成本地通用底包 `armada-base.ext4.zst`。需要安装
`zstd`。底包预装内核模块、输入法、交换空间配置和系统监视器插件，留出本机固件和
蓝牙地址的注入步骤。

```sh
sudo bash armada/build-opd2515-base-rootfs.sh \
  OCI_CACHE RAW_CONFIG KERNEL_ARTIFACTS RPM_CACHE MONITOR_ASSETS NEW_WORK NEW_BASE
```

底包生成后，给 `build-opd2515-from-source.sh` 追加 `NEW_BASE` 目录即可复用。
使用底包时，原来的 `OCI_CACHE`、`RAW_CONFIG`、`RPM_CACHE` 和 `MONITOR_ASSETS`
参数传 `-`。本机仍需从 ColorOS 采集材料并生成与目标设备匹配的启动负载和最终根镜像。
底包是安装输入，直接刷入前需要完成本机组装。

如果底包以分卷提供，将全部 `armada-base.ext4.zst.part-*`、`PARTS.SHA256SUMS`、
`SHA256SUMS` 和 `opd2515-build.lock.json` 下载到同一目录。用 Linux 或 WSL 执行：

```sh
bash scripts/join-opd2515-base-rootfs.sh DOWNLOAD_DIRECTORY
```

合并脚本会校验每卷和完整文件，生成 `armada-base.ext4.zst`。把下载目录作为
`PREBUILT_BASE_DIRECTORY` 传给本机组装脚本。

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

同机型 macOS 项目将预构建启动包、系统盘的本机准备、外置固件和脱线双启动拆开。
ArmadaOS 采用相同的发布顺序，沿用现有 Linux 内核、驱动与 GBL 菜单。
[同机型首次安装说明](https://github.com/GuangYiDing/OPPO-Pad-Mini-macOS-Release/blob/v0.3.2/docs/FIRST_TIME_INSTALL.md)
和[双启动说明](https://github.com/GuangYiDing/OPPO-Pad-Mini-macOS-Release/blob/v0.3.2/docs/DUALBOOT_GUIDE.md)。

ArmadaOS 的候选包沿用现有 BDS。为 Linux 单独生成并校验 EFI 与内核启动负载，
保留已验证入口，然后通过新入口验证冷启动和回退。macOS 的 DarwinBoot、UniXNU
二进制和分区操作属于该项目自己的启动路径。我们的测试机已经使用独立的
`armada-esp` 和 `armada-root`，公开构建和根分区安装脚本均不修改 GPT。

### 预构建 EFI 的本机配置

维护者可设置 `OPD2515_EFI_ROOT_CONFIG=1` 后运行本页的源码构建命令。新测试入口
为 `NativeArmadaCfg.efi`，由 Linux 在启动时从
现有 `armada-esp` 只读读取 `EFI/Armada/ArmadaRoot.cfg`。配置记录目标 GPT 分区
和 ext4 文件系统的 UUID，启动时会同时核对这两个标识。换一台设备可以生成新的小配置。

```sh
python3 armada/early-boot/efi/write-armada-root-config.py \
  armada-root.ext4 armada-root-partuuid ArmadaRoot.cfg
```

这是预构建启动链的测试入口。通用镜像仍需将设备固件与扬声器配置从预构建内核分离，
并验证首次安装、GBL 启动及 ColorOS 回退。旧的固定 UUID 入口可继续使用原来的配套镜像。
使用新入口的本机安装包还包含 `ArmadaRoot.cfg`。Windows 安装器会在传输前核对它指向
本包声明的分区及系统盘。已有内容与本包不同的 EFI 文件会由预检拦下。

设置 `OPD2515_EXTERNAL_EARLY_FIRMWARE=1` 可以构建下一阶段的测试入口
`NativeArmadaFw.efi`。它同样使用 `ArmadaRoot.cfg`，并将 Wi‑Fi、Adreno 和 NXP
扬声器库共 21 份资源存放在本机根镜像的 `/var/lib/opd2515/early-firmware`。
安装时可用 `initramfs_stock.py` 从已校验的 ColorOS 采集目录单独生成这批文件。
启动时 Linux 会先只读挂载根分区，校验后才把资源载入内存。
当前内核仍含内建 QUP、蓝牙固件和依据扬声器 ACDB 编译的模块。这批测试文件需留在本机。

从源码生成的启动包和根镜像已配套刷入一台 OPD2515，根分区完整读回通过。
Runtime 入口通过拔线冷启动和 ColorOS 往返测试。刷入时保留了原回退入口。
默认关闭调试 shell 的 Public 候选也通过拔线冷启动，桌面检查确认两项 USB
串口服务均为 `masked-runtime`。
源码预览面向已经配置好 BDS 和 Armada 分区的 OPD2515。预览包提供构建和根分区写入脚本，
包含设备数据的启动负载和根镜像由使用者在本机生成。
详见[部署与发布清单](armada-deployment-checklist.zh-CN.md)。
