# Installing ArmadaOS on OPD2515

[中文安装指南](opd2515-user-install.zh-CN.md) · [Agent guide](agent-install.zh-CN.md) · [Recovery](recovery.md)

## Choose a layout

| Goal | Requirements and limits |
| --- | --- |
| Keep ColorOS and ArmadaOS | Tested on an unlocked OPD2515 with GBL/BDS, rooted ColorOS, an existing 512 MiB FAT32 `armada-esp` on sda16 and an `armada-root` of at least 32 GiB on sda17. |
| Use ArmadaOS every day | Keep ColorOS for firmware collection and recovery. Choose `EFI/Armada/NativeArmadaLocal.efi` in BDS at each boot. Normal Boot returns to ColorOS. |
| Remove ColorOS | The installer depends on ColorOS. A Linux-only installation and recovery procedure is unavailable. |

A stock tablet needs partition preparation and an existing GBL/BDS installation.
The installer leaves GPT and Android boot slots alone. If another OS occupies the
Armada partition or the layout differs, stop at inspection.

## Install on an existing layout

1. Back up your data, Armada root and EFI files. Verify that Normal Boot starts ColorOS.
   Check [model, unlock state and partitions](first-install.zh-CN.md). Compatibility
   depends on actual firmware and layout. The tested ColorOS build is an example.
2. On Windows install Python 3.11 or later and Android Platform-Tools. Start ColorOS,
   connect one tablet, enable USB debugging and authorize the computer.
3. Download the [Windows installer](https://github.com/Axiang-dev/oppo-pad-mini-linux/archive/refs/tags/opd2515-rootfs-preview1.zip) and extract it. Put the four
   [rootfs parts](https://github.com/Axiang-dev/oppo-pad-mini-linux/releases/tag/opd2515-rootfs-preview1), `SHA256SUMS`, both `.sha256` files and both JSON manifests
   together in a separate folder. See the [file list](opd2515-user-install.zh-CN.md).
4. Open `Install-Armada.cmd` and select the folder of parts. The installer collects
   firmware, calibration and Bluetooth identity from this tablet. Keep the resulting package private. Typing `INSTALL`
   overwrites the Armada filesystem and adds matching EFI files. Keep power and USB
   connected until root readback and EFI verification finish.
5. Reboot into ArmadaOS using BDS. Check the display, audio, networking and input.
   The ext4 filesystem starts at 32 GiB. See the [optional capacity tool](storage.zh-CN.md)
   to use more of a larger partition.

The [RAM-only diagnostic build](building.md) belongs to earlier display experiments.
