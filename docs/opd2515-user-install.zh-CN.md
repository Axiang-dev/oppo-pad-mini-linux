# 已有 Armada 布局的 OPPO Pad Mini 安装指南

适用设备是 **OPD2515**。本流程适合已经能从 BDS 进入 ColorOS、已有 `armada-esp`
和 `armada-root` 分区的平板。`NativeArmadaLocal.efi` 安装可在现有
EFI 分区创建 `EFI/Armada` 目录。旧启动组合继续使用各自的回退入口。
原厂状态平板的 BDS 安装和分区建立还没有面向普通用户的教程。
当前安装器要求 EFI 和根分区分别位于 `sda16` 和 `sda17`。如果原 Armada
分区已经用于 macOS，安装预检会停止。保留 macOS 的布局需要另外适配和验证。

使用 Codex 等 AI 助手执行时，请从 [AI Agent 安装指南](agent-install.zh-CN.md) 开始。

## 1. 准备电脑和平板

在 Windows 上准备 ADB，确保打开 PowerShell 后可以运行 `adb devices`。
[下载 Google Platform-Tools](https://developer.android.com/tools/releases/platform-tools)。

让平板进入已 root 的 ColorOS，开启 USB 调试，用数据线直连电脑，并在平板上授权。
最终写入会覆盖 Armada 根分区。先留存需要保留的数据，以及原系统配套的恢复文件。

## 2. 准备发布版启动文件和系统盘

面向用户的路线采用维护者编译、用户安装的方式。用户取得预构建的 Linux 启动文件和系统盘，
从自己的 ColorOS 取得固件及蓝牙地址，再把配套文件装进已有的 Armada 布局。
公开的通用套件仍在验收。这份指南适用于已准备好本机配套安装包的设备。

本机安装包包含 `armada-root.ext4.gz`、镜像校验文件、`SHA256SUMS`、配套 EFI 和
启动镜像、`NativeMulti.dtb`、`armada-root-partuuid` 以及本机的 `bluetooth-address`。
维护者可按[构建说明](opd2515-install-preparation.md)生成这些文件。

## 3. 双击安装入口

解压 Windows 安装工具，双击 `Install-Armada.cmd`，按提示选择本机安装包目录。
工具会检查包和目标设备是否匹配。

检查通过后，窗口会提示输入 `INSTALL`。确认可以覆盖本机 Armada 根分区时才输入。
随后安装器会校验、写入根镜像、完整读回，再将配套 EFI 写入启动分区。
也可以用下面的 PowerShell 命令分开执行检查和写入。

### PowerShell 检查

平板停在 ColorOS 桌面，数据线保持直连。打开 Windows PowerShell，进入解压后的
项目目录。运行 `adb devices`，记下设备编号。把下面三项替换成你自己的实际值。

```powershell
$serial = 'adb devices 显示的设备编号'
$package = '本机安装包的完整路径'
$address = '本次采集的 bluetooth-address 文件的完整路径'
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\install-opd2515.ps1 -Serial $serial -PackageDirectory $package -BluetoothAddressFile $address
```

预检也会读取完整压缩镜像并核对 SHA-256，耗时取决于镜像大小和磁盘速度。
看到 `ARMADA_ESP_PREFLIGHT_VERIFIED` 和 `Checks passed` 后可以进行下一步。
如果 EFI 入口已存在但哈希不同，检查会停止。请让维护者确认恢复文件和升级路径。

### PowerShell 写入

确认可以覆盖本平板的 Armada 根分区后，在同一个 PowerShell 窗口执行：

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\install-opd2515.ps1 -Serial $serial -PackageDirectory $package -BluetoothAddressFile $address -Write
```

传输、解压、写入和整镜像读回都需要时间。看到 `Writing only ...` 或
`Reading back ...` 时继续保持数据线和电源连接。传输阶段如果明确报可续传错误，
保持在 ColorOS 并用同一个包重试。写入阶段报错时，保留日志并停在 ColorOS。

待出现 `ARMADA_ROOT_INSTALL_VERIFIED` 和 `ARMADA_ESP_INSTALL_VERIFIED` 后，正常重启。
在 BDS 选择安装器最后一行提示的 EFI 文件。进桌面后检查触控、Wi-Fi、
扬声器，以及系统监视器中的 8 GiB 交换空间。

如果新入口无法启动，先从 BDS 回 ColorOS。原 EFI 回退入口仍可选择。要恢复以前的
Armada 系统和数据，还需要刷回当时与它配套的根镜像或个人备份。

## 已安装系统的小更新测试

目前有一个电脑端验证过的试验入口，用于更换已安装的 Adreno 系统监视器插件。
更新包需要与当前插件及 Armada 的 Qt/KDE 库版本匹配。它只替换插件，并在同一个
用户目录保存旧插件。首次安装仍按上面的流程进行。

在 Armada 桌面以普通用户打开 Konsole，进入已校验并解压的更新包目录。
更新工具会重新启动正在运行的监视器后台服务。执行后可重新打开系统监视器查看读数。

```sh
python3 monitor-update.py check
python3 monitor-update.py apply
```

如果需要恢复该包更新前保存的插件，可以在同一目录执行 `python3 monitor-update.py rollback`。
此试验入口还需真机验证。
