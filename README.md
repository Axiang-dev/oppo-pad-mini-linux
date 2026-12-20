# OPPO Pad Mini · ArmadaOS

[简体中文](README.zh-CN.md) · [Releases](https://github.com/Axiang-dev/oppo-pad-mini-linux/releases) · [Kernel sources](https://github.com/Axiang-dev/oppo-pad-mini-linux-kernel)

Native ARM64 ArmadaOS and KDE Plasma for the OPPO Pad Mini **OPD2515**, with **Snapdragon 8 Gen 5 (SM8845)** and Adreno 829. BDS can select ColorOS or ArmadaOS on a prepared tablet. [OPPO specifications](https://store.oppo.com/cn/app/product/index?skuId=39996)

## Install ArmadaOS

The tested setup keeps ColorOS and ArmadaOS on an unlocked OPD2515 with
GBL/BDS, rooted ColorOS and existing `armada-esp` and `armada-root` partitions.
Back up your Armada data before installation. The installer overwrites the Armada filesystem.

- [Dual boot and recovery](docs/installation.md) · [Windows guide](docs/opd2515-user-install.zh-CN.md) · [Agent commands](docs/agent-install.zh-CN.md)
- [Choose a filesystem size](docs/storage.zh-CN.md) within the existing Armada partition. The initial image is 32 GiB.
- Use BDS to start ArmadaOS daily. Keep ColorOS for firmware collection and recovery. Linux-only installation is unsupported.

### Download ArmadaOS Rootfs Preview 1

[System image](https://github.com/Axiang-dev/oppo-pad-mini-linux/releases/tag/opd2515-rootfs-preview1) · [Windows installer](https://github.com/Axiang-dev/oppo-pad-mini-linux/archive/refs/tags/opd2515-rootfs-preview1.zip) · [Nine direct download links](docs/opd2515-user-install.zh-CN.md)

Place the four parts (about 6.71 GiB), three checksum files and two manifests in one folder.
Extract the Windows installer separately. Start ColorOS, connect the tablet and open
`Install-Armada.cmd`. Choose the folder of parts. The installer verifies the image and
collects the tablet's firmware, speaker calibration and Bluetooth address. Review the
plan before typing `INSTALL`. Then boot `EFI/Armada/NativeArmadaLocal.efi` in BDS.

Steam is included. ColorOS `16.0.10.500` was tested. Other versions depend on the files
and layout detected. [Actions](https://github.com/Axiang-dev/oppo-pad-mini-linux/actions/runs/50667014877)
verified all 15 asset digests.

### Install with an AI agent

Open the repository in Codex, Claude Code or Cursor and send this prompt.

> Follow AGENTS.md and the Agent guide. Inspect the OPD2515 and its existing BDS and partition layout first. Reuse my prepared package or follow the public preparation route. Show the write plan and recovery steps, wait for my approval, then install and guide the first boot. Ask separately before filesystem growth.

## Tested hardware and features

| Area | Device evidence |
| --- | --- |
| Dual boot and storage | Full root image readback, unplugged cold boot, and booting both ColorOS and ArmadaOS passed. |
| Display and controls | Plasma, touch, brightness, volume buttons, and short-press locking worked. |
| Wi-Fi, Bluetooth, and audio | WCN7750 Wi-Fi, Bluetooth pairing, and internal speaker playback worked. Firmware, Bluetooth identity, and audio calibration come from the user's own tablet. |
| USB and controllers | USB hub, keyboard, mouse, 2.4 GHz XInput and Bluetooth PlayStation modes have passed device tests. |
| Input | Plasma touch keyboard and physical keyboard English and Pinyin switching worked. |
| Memory and monitoring | About 10.38 GiB usable RAM and 8 GiB swap were measured. The Plasma monitor showed CPU, GPU, RAM, and swap. |
| Charging and sleep | Basic USB charging and selected suspend and wake scenarios worked. SUPERVOOC, longer battery sleep, and wider game compatibility remain open. |
| Steam | WRC 9 and Euro Truck Simulator 2 ran on an earlier desktop build. Vulkan and gaming on the cloud-built candidate need retesting. |

These device results come from previously installed builds. The cloud-built parts have not been flashed separately. [Device validation checklist](docs/armada-deployment-checklist.zh-CN.md)

## Build and recovery

- [Build and package](docs/opd2515-install-preparation.md) · [Installation and recovery](docs/opd2515-user-install.zh-CN.md) · [Firmware and licensing](firmware/README.md)
- [Caihong Linux](https://github.com/Osilvfe/caihong-linux-rootfs) informed the CI packaging and dual-boot documentation.

This is an unofficial port. The companion kernel repository holds the Linux source, and this repository maintains the EFI loader, system image, and installer.
