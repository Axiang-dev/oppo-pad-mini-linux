# ArmadaOS for OPPO Pad Mini

> This branch keeps #188 as the build default. [Test build #194](docs/experiments.md#native-test-194) reached KDE, resumed from sleep and ran Alien Swarm with Turnip Devel. For installation, use the Preview 2 installer and its matching assets.

[简体中文](README.zh-CN.md) · [Download Preview 2](https://github.com/Axiang-dev/oppo-pad-mini-linux/releases/tag/opd2515-rootfs-preview2) · [Installation guide](docs/installation.md) · [Upstream alignment plan (Chinese)](docs/opd2515-upstream-plan.zh-CN.md)

Run ARM64 Linux with KDE Plasma on the OPPO Pad Mini (**OPD2515**), powered by the **Snapdragon 8 Gen 5 (SM8845)** and Adreno 829. This unofficial port keeps ColorOS available through the GBL boot menu (BDS). [OPPO specifications](https://store.oppo.com/cn/app/product/index?skuId=39996)

## Install Preview 2

This release supports **ColorOS and ArmadaOS dual boot on a prepared OPD2515**. You need an unlocked bootloader, working GBL/BDS, rooted ColorOS with USB debugging, and existing `armada-esp` and `armada-root` partitions. [Check the prerequisites](docs/installation.md#before-you-start) before downloading. **Installation overwrites the ArmadaOS root partition. Back up its data and EFI files first.**

1. Extract the [Windows installer](https://github.com/Axiang-dev/oppo-pad-mini-linux/archive/refs/tags/opd2515-rootfs-preview2.zip). Put the four rootfs parts (about 6.71 GiB), three checksum files and two manifests in a separate folder. [Download list](docs/opd2515-user-install.zh-CN.md#2-下载同一版的文件)
2. Connect the tablet in ColorOS and authorize USB debugging. Open `Install-Armada.cmd` and select the download folder. The tool joins and verifies the image, then collects firmware, speaker calibration and the factory Bluetooth address from your tablet.
3. Review the write plan before typing `INSTALL`. After verification, restart and choose `EFI/Armada/NativeArmadaLocal.efi` in BDS. Choose **Normal Boot** to return to ColorOS.

The installed filesystem starts at **32 GiB**. On a larger existing Armada partition, you can [choose a larger filesystem size](docs/storage.zh-CN.md). For everyday ArmadaOS use, select its EFI entry at startup. Removing ColorOS is outside the supported installation path.

### Let an AI agent guide the installation

Open the extracted [main branch](https://github.com/Axiang-dev/oppo-pad-mini-linux/archive/refs/heads/main.zip) in Codex and ask `$install-opd2515-armada` to check your tablet and prepare Preview 2. The [skill](.agents/skills/install-opd2515-armada/SKILL.md) offers a first-boot filesystem size and an on-demand USB login with local accounts and sudo. It checks the existing partitions and waits for approval before writing. Preview 2 still overlays /usr in memory, so installed RPMs can disappear on reboot. Back up any games or saves you want to keep first.

See the [test handoff](docs/opd2515-active.zh-CN.md), [verified results](docs/opd2515-done.zh-CN.md) and [open issues](docs/opd2515-pending.zh-CN.md) in Chinese. [Native #200](docs/experiments.md#first-boot-of-200) displayed a clear desktop on its first restart from ColorOS. Wake artifacts remain under investigation. The public image is unchanged.

Open the extracted installer folder in Codex, Claude Code or Cursor and send this prompt. [Agent guide](docs/agent-install.zh-CN.md)

> Follow AGENTS.md and the installation guide for OPD2515. Check my existing GBL/BDS and partitions first. Prepare the matching Preview 2 files and show the write targets and recovery steps. Wait for my approval before writing the tablet partitions, then guide the first boot.

## Hardware support

| Feature | Support |
| --- | --- |
| Desktop and controls | KDE Plasma and touch. Brightness, volume buttons and power-button screen locking are supported. |
| Audio and networking | Internal speakers, Wi-Fi and Bluetooth. |
| USB and controllers | USB hub keyboards and mice work after reconnecting the hub on Preview 2. Earlier installations also exercised 2.4 GHz XInput and Bluetooth PlayStation modes. |
| Typing | Plasma touch keyboard and physical keyboard switching between English and Pinyin with `Ctrl+Space`. |
| System Monitor | CPU, Adreno GPU, RAM and swap readings. The image configures 8 GiB of swap. |
| Charging and suspend | Basic USB charging. Earlier builds passed short suspend tests. The screen can show corruption after wake. SUPERVOOC and extended battery suspend are outside the supported scope. |
| Steam | The client is included. Game compatibility varies. |

The [hardware status page](docs/status.md) identifies which results came from Preview 2 and links to the device records.

## Build and recover

- [Version changes](CHANGELOG.md) · [Return to ColorOS or restore ArmadaOS](docs/recovery.md)
- [Build the system and boot files](docs/opd2515-install-preparation.md) · [Linux kernel source](https://github.com/Axiang-dev/oppo-pad-mini-linux-kernel) · [Firmware policy](firmware/README.md)
