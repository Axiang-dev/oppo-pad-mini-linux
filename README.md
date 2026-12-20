# OPPO Pad Mini · ArmadaOS

[简体中文](README.zh-CN.md) · [Releases](https://github.com/Axiang-dev/oppo-pad-mini-linux/releases) · [Kernel sources](https://github.com/Axiang-dev/oppo-pad-mini-linux-kernel)

This community port runs native ARM64 ArmadaOS with KDE Plasma on the OPPO Pad Mini **OPD2515**. The tablet uses **Snapdragon 8 Gen 5 (SM8845)** with Adreno 829. BDS can boot either ArmadaOS or ColorOS. [OPPO specifications](https://store.oppo.com/cn/app/product/index?skuId=39996)

## Install with an AI agent

Open this repository in Codex, Claude Code, or Cursor on Windows, then send this prompt.

> Follow AGENTS.md and docs/agent-install.zh-CN.md to install ArmadaOS. Inspect my OPD2515 and its partitions, download the matching prebuilt files, and collect firmware from my ColorOS. Show me the write plan and wait for approval, then install and guide me through the first BDS boot.

The workflow requires rooted ColorOS, authorized USB debugging, and existing BDS, `armada-esp` and `armada-root`. Testing used ColorOS 16.0.10.500. Preparation uses ADB, Python 3.11 or newer, and Ubuntu 24.04 WSL. The agent assembles the image from prebuilt files and the pinned upstream Armada base without compiling the kernel. [Agent guide](docs/agent-install.zh-CN.md)

## Hardware and firmware

| Area | Device evidence |
| --- | --- |
| Dual boot | The 32 GiB root image matched its full readback. The owner confirmed unplugged cold boot and return to ColorOS with `NativeArmadaLocal.efi`. |
| Wi-Fi | Native Linux Wi-Fi connected on the test tablet. Installation stages that tablet's WCN7750 firmware and board data for early boot. |
| Bluetooth | Pairing passed on the newer EFI entry. Installation stages the tablet's radio firmware and factory Bluetooth address. |
| Speakers | Internal speaker playback passed. Audio firmware and calibration are collected from the tablet during local preparation. |
| Display and controls | The device tests covered Plasma, touch, brightness, volume buttons and short-press locking. |
| USB and controllers | USB hub, keyboard, mouse and 2.4 GHz controller worked. Some suspend scenarios were tested. |
| Graphics and memory | Adreno 829, KDE monitoring, approximately 10.38 GiB of usable RAM and 8 GiB of swap were verified. |
| Input | Plasma touch keyboard and physical keyboard Pinyin and English switching were tested. |

Validation covered one OPD2515. First-time BDS and partition setup, SUPERVOOC, and wider suspend and game compatibility remain open. [Device validation checklist](docs/armada-deployment-checklist.zh-CN.md)

## Build and recovery

- [Build and package for this device](docs/opd2515-install-preparation.md)
- [Install an existing local package](docs/opd2515-user-install.zh-CN.md)
- [Recovery and historical diagnostics](docs/recovery.md)
- [Firmware policy](firmware/README.md) and [licensing](NOTICE)

The kernel repository holds the complete Linux source. This repository maintains the EFI loader, stock firmware collection, system assembly and installation.
