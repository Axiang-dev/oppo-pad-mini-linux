# OPPO Pad Mini · ArmadaOS

[简体中文](README.zh-CN.md) · [Releases](https://github.com/Axiang-dev/oppo-pad-mini-linux/releases) · [Kernel sources](https://github.com/Axiang-dev/oppo-pad-mini-linux-kernel)

Native ARM64 ArmadaOS and KDE Plasma for the OPPO Pad Mini **OPD2515**, with **Snapdragon 8 Gen 5 (SM8845)** and Adreno 829. BDS can select ColorOS or ArmadaOS on a prepared tablet. [OPPO specifications](https://store.oppo.com/cn/app/product/index?skuId=39996)

## Install

**The [public Agent preview](https://github.com/Axiang-dev/oppo-pad-mini-linux/releases/tag/opd2515-agent-preview1) contains five boot and support assets.** A complete installation also needs a root filesystem. [GitHub Actions](https://github.com/Axiang-dev/oppo-pad-mini-linux/actions/runs/50667014877) built a 32 GiB image and uploaded four parts totaling about 6.71 GiB to an unpublished draft. Public downloads are on hold pending [redistribution clearance for Steam and other components](firmware/README.md).

1. **Check the tablet.** Back up your data. You need an unlocked bootloader, an EFI-capable GBL/BDS, rooted ColorOS with USB debugging, and existing Armada partitions. [First-install checks](docs/first-install.zh-CN.md)
2. **Choose your installation path.** With matching rootfs parts or a prepared local package, use the [Windows installer](docs/opd2515-user-install.zh-CN.md) without WSL. If you only have the public preview assets, follow the [WSL preparation guide](docs/agent-install.zh-CN.md#agent-命令).
3. **Install for dual boot.** Open `Install-Armada.cmd`. For a split image the tool collects firmware, calibration and the Bluetooth address from your own ColorOS. Review the plan. Typing `INSTALL` approves overwriting `armada-root` and deploying EFI files. After installation, select `EFI/Armada/NativeArmadaLocal.efi` in BDS.

Dual boot passed device testing on the prepared layout. Linux-only installation and stock repartitioning remain untested. ColorOS `16.0.10.500` was tested. The installer checks the device layout and available firmware.

### Install with an AI agent

Open the repository in Codex, Claude Code, or Cursor and send this prompt.

> Follow AGENTS.md and the Agent installation guide. Check GBL/BDS and my OPD2515 partitions first. Use matching prebuilt rootfs parts and collect firmware and Bluetooth identity from this tablet's ColorOS. Show the write plan and wait for my approval, then install and guide the first BDS boot.

[Agent installation guide](docs/agent-install.zh-CN.md)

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
