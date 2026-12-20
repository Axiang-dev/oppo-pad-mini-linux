# ArmadaOS on OPPO Pad Mini

[简体中文](README.zh-CN.md) · [Releases](https://github.com/Axiang-dev/oppo-pad-mini-linux/releases) · [Kernel sources](https://github.com/Axiang-dev/oppo-pad-mini-linux-kernel)

This community port runs native ARM64 ArmadaOS with KDE Plasma on the OPPO Pad Mini **OPD2515 / Snapdragon 8s Gen 4 (SM8845)** and keeps ColorOS available through BDS. Validation covers one tablet with ColorOS 16.0.10.500 and an existing Armada partition layout.

## AI-assisted installation

Open this repository in Codex, Claude Code, or Cursor, then paste this prompt.

> Follow AGENTS.md and docs/agent-install.zh-CN.md to install ArmadaOS on my OPD2515. Start with a read-only inspection, prepare and verify the installation files, and show me the write plan. Wait for my approval before writing, then guide me through the first BDS boot.

The agent can prepare the pinned system and collect stock files from the selected
tablet. The owner authorizes USB debugging and disk writes, and selects the
first boot entry. This workflow requires an existing Armada BDS and partition
layout and rooted ColorOS. Preparing a package from the repository uses
Ubuntu 24.04 on x86-64 WSL. [Agent workflow](docs/agent-install.zh-CN.md)

## Manual installation

[Preview 2](https://github.com/Axiang-dev/oppo-pad-mini-linux/releases/tag/opd2515-preview2) contains source code and checksums. The Windows installer accepts a prepared installation package. Current device requirements are rooted ColorOS, authorized USB debugging, and an existing BDS layout with `armada-esp` and `armada-root`. Maintainers can prepare packages on a Linux or WSL build host using firmware and factory data collected from the target tablet.

A 32 GiB root image and `NativeArmadaLocal.efi` have been installed and verified on
the test tablet. Preparation generates the matching files on the owner's
computer using the tablet's stock firmware, speaker calibration and Bluetooth
address. Stock tablets need separate BDS and partition preparation.

- [Installation guide for an existing Armada layout](docs/opd2515-user-install.zh-CN.md)
- [Local build and installation instructions](docs/opd2515-install-preparation.md)
- [Recovery and historical diagnostics](docs/recovery.md)

## What works on the test tablet

| Area | Verified result |
| --- | --- |
| Dual boot | The 32 GiB root partition passed full SHA-256 readback and ext4 checks. The owner confirmed unplugged cold boot and return to ColorOS with `NativeArmadaLocal.efi`. |
| Display and input | Plasma desktop, touchscreen, brightness adjustment, volume keys, and short-press power-button locking. |
| Sound and wireless | Internal speaker playback, Wi-Fi and Bluetooth. Firmware and the factory Bluetooth address are collected during local preparation. |
| USB and controllers | USB hub, keyboard, mouse and 2.4 GHz receiver. Earlier tests also verified Bluetooth gamepad mapping and USB device recovery after sleep. |
| GPU and monitoring | Adreno 829 and KDE sensors for CPU, GPU, physical memory and swap. GPU load increased during window movement in testing. |
| Memory and swap | Linux reports approximately 10.38 GiB of physical memory and 8 GiB of swap. |
| Chinese and English input | Plasma touch keyboard and physical-keyboard Pinyin/English switching were tested. |
| USB console | The Public entry masks the diagnostic root shell and serial login service. Both reported `masked-runtime` on the tablet. |

The [validation checklist](docs/armada-deployment-checklist.zh-CN.md) records the test scope. Remaining work includes first-time BDS and partition setup for stock tablets, SUPERVOOC, and broader suspend, Vulkan and Steam compatibility checks on the release build.

## Source repositories

This repository contains the ArmadaOS build, firmware collection, EFI, root filesystem staging and installation tools. The [kernel repository](https://github.com/Axiang-dev/oppo-pad-mini-linux-kernel) contains the full Linux source tree and CI workflow. The [build lock](armada/opd2515-build.lock.json) pins the tested kernel #184 commit and ArmadaOS base image.

This is an unofficial community project. See the [license and attribution](NOTICE) and the [firmware policy](firmware/README.md).
