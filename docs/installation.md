# Install ArmadaOS on OPPO Pad Mini

[简体中文](opd2515-user-install.zh-CN.md) · [AI Agent guide](agent-install.zh-CN.md) · [Recovery](recovery.md)

## Before you start

- Use an **OPD2515** with an unlocked bootloader, working GBL/BDS and rooted ColorOS. Confirm that **Normal Boot** in BDS starts ColorOS.
- The supported layout has a 512 MiB FAT32 `armada-esp` on `sda16` with an `EFI` directory, and an `armada-root` of at least 32 GiB on `sda17`. If the tablet still has its stock layout or those partitions are in use by another OS, stop at the [prerequisite checks](first-install.zh-CN.md). Installing GBL and creating partitions require separate preparation.
- Back up the existing ArmadaOS root and EFI files if you want to recover them. Back up personal files separately. The installation replaces the ArmadaOS root filesystem.
- Use Windows with [Android Platform-Tools](https://developer.android.com/tools/releases/platform-tools) and Python 3.11 or later. Check that PowerShell can run `adb devices` and `python --version`. ColorOS 16.0.10.500 is the device test baseline. Compatibility depends on the detected files and layout.

For the stock-layout preparation method, the macOS project documents backing up GPT and shrinking the userdata filesystem from rooted ColorOS on the same tablet. Use the ArmadaOS partition names and order listed above, with boundaries calculated for your tablet. The macOS partition names and example sector numbers are specific to its own layout. [OPD2515 partitioning reference](https://github.com/GuangYiDing/OPPO-Pad-Mini-macOS-Release/blob/main/docs/FIRST_TIME_INSTALL.md#第-2-步备份-gpt无损缩小-userdata-并划出-p16-unixnu)

## Download and install Preview 2

1. Extract the [Windows installer](https://github.com/Axiang-dev/oppo-pad-mini-linux/archive/refs/tags/opd2515-rootfs-preview2.zip). From [Rootfs Preview 2](https://github.com/Axiang-dev/oppo-pad-mini-linux/releases/tag/opd2515-rootfs-preview2), save the four rootfs parts, three checksum files and two JSON manifests to one separate folder. Keep their original filenames. The parts total about 6.71 GiB. Leave about 8 GiB of additional space in that folder for the joined image and tablet-specific files. [List of all nine files](opd2515-user-install.zh-CN.md#2-下载同一版的文件)
2. Start rooted ColorOS, enable USB debugging and connect the tablet directly to the PC. Approve the USB debugging prompt on the tablet. Connect only the tablet you are installing to. Leave about 8 GiB free in ColorOS for temporary image files.
3. Double-click `Install-Armada.cmd` in the extracted folder. When prompted, enter the path to the download folder. The tool fetches the matching boot files and reads the firmware, speaker calibration and Bluetooth address from the connected tablet. Keep the resulting package private.
4. Check the target and backup plan, then type `INSTALL` if you agree to overwrite ArmadaOS. Keep the USB cable connected until the installer finishes verifying the root image and EFI files.
5. Restart normally and choose `EFI/Armada/NativeArmadaLocal.efi` in BDS. At the desktop, check touch, Wi-Fi, speakers and any peripherals you use. For more space, see the [capacity guide](storage.zh-CN.md).

## Reinstall or recover

Reinstalling Preview 2 also overwrites `armada-root`. If the preflight reports existing EFI files with different contents, stop and save the matching root and EFI backups before resolving the conflict. To return to ColorOS, restart and select **Normal Boot**. For transfer errors or an unbootable ArmadaOS installation, see [recovery](recovery.md).
