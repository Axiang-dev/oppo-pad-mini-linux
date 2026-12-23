# OPD2515 安装包构建

本页用于维护者构建。安装已公开的镜像请使用 [Rootfs Preview 2](https://github.com/Axiang-dev/oppo-pad-mini-linux/releases/tag/opd2515-rootfs-preview2) 和 [Windows 安装指南](opd2515-user-install.zh-CN.md)。

## Cloud build of new boot assets

[The boot assets workflow](../.github/workflows/armada-boot.yml) builds
`NativeArmadaLocal.efi`, its kernel payload and the matching system addon
from the pinned Linux source. The starter asset lock provides the verified
EFI device-tree template and existing system overlay. The build replaces
the overlay's kernel modules and Bluetooth address service with the
matching versions. ColorOS firmware, calibration and Bluetooth identity
are collected by the installer on the owner's device.

The workflow produces an Actions artifact with the five boot and
support files, the build lock and their checksums. A maintainer can pin
those verified files for the rootfs build and release draft. The workflow
does not create a release.


已有配套系统分卷或本机安装包时，直接按[Windows 安装指南](opd2515-user-install.zh-CN.md)操作。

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
工作流可重新生成根镜像，也可通过 `rootfs_run` 复用已验证的构建。它把同版启动文件、分卷与校验文件上传到 Release 草稿，再核对 GitHub 提供的附件摘要。公开前处理上游镜像中各组件的再分发条件。

持有同一次构建的分卷、`SHA256SUMS`、`armada-root.ext4.sha256`、
`armada-root.ext4.gz.sha256`、`opd2515-build.lock.json` 和 `opd2515-release-assets.json` 时，
可通过 [Agent 安装入口](agent-install.zh-CN.md)的 `Prepare -RootfsDirectory` 在 Windows 上准备。
Agent 合并分卷、核验镜像，从该平板的 ColorOS 采集固件、校准与蓝牙地址。获准刷入后，它先读回
验证通用镜像，再把设备文件写进根分区，卸载重挂核对后部署 EFI。下载端使用 Windows、ADB 和 Python。
Preview 2 复用了已通过真机安装的 [启动构建](https://github.com/Axiang-dev/oppo-pad-mini-linux/actions/runs/51073441952) 和 [根镜像构建](https://github.com/Axiang-dev/oppo-pad-mini-linux/actions/runs/51276990800)。见[安装与读回记录](experiments.md#armadaos-installer-build-verification)。

## 从源码生成启动包和根镜像

这一节用于维护者构建。需要在 Windows 自动准备本机构建环境时，在项目目录运行
`powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\install-opd2515-interactive.ps1 -PrepareFromSource`。
它使用 x86-64 Ubuntu 24.04 WSL。用户持有配套安装包时直接使用 `Install-Armada.cmd`。

如果要重建启动包，准备[构建锁定文件](../armada/opd2515-build.lock.json)指定的内核源码归档（[Preview 2 对应的内核提交](https://github.com/Axiang-dev/oppo-pad-mini-linux-kernel/tree/a47efd786f2fca32eeb7771b43ba9ebce229bb90)）、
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

## 维护者复现旧版内置固件启动包

以下配方适用于早期的本地构建。公开版使用 [NativeArmadaLocal](agent-install.zh-CN.md) 和本机提取的独立固件。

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

## 维护者使用的中间底包（zst）

下文的 `armada-base.ext4.zst` 仅用于源码构建缓存。Windows 安装器读取的是 `armada-root.ext4.gz` 分卷。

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

## 维护者单独写入旧版根镜像

本节只适用于已部署配套 EFI、手头有未压缩根镜像的环境。首次安装请使用[完整安装器](opd2515-user-install.zh-CN.md)。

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

## 本机插件更新实验

系统监视器插件的独立更新工具和对应版本要求见[构建基线](../armada/OPD2515-BASELINE.md)。该工具用于维护者测试，公开镜像重装按[安装指南](opd2515-user-install.zh-CN.md)执行。

## EFI 启动文件与本机输入

当前公开启动入口为 `EFI/Armada/NativeArmadaLocal.efi`。配套的内核镜像、两个设备树和系统适配包由[附件清单](../armada/opd2515-release-assets.json)锁定。用户本机负责生成或提供以下内容。

- `ArmadaRoot.cfg` 记录本机 GPT 分区标识和 ext4 文件系统 UUID，启动时校验两者。
- 五个 `Radio-*` 文件来自本机 ColorOS，随 EFI 部署。
- 启动时需要的 21 份资源保存在根文件系统的 `/var/lib/opd2515/early-firmware`。扬声器校准、ADSP 文件与蓝牙地址也由本机提供。

早期的 Runtime、Public、Cfg、Fw 和 Radio 入口分别验证过不同环节。不要混用旧入口与新镜像。维护者可参考[早期启动构建说明](../armada/early-boot/README.md)及[部署记录](armada-deployment-checklist.zh-CN.md)。
