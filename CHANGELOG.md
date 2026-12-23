# Changelog

## [ArmadaOS Rootfs Preview 2](https://github.com/Axiang-dev/oppo-pad-mini-linux/releases/tag/opd2515-rootfs-preview2)

- USB host startup and reconnect handling have been updated. A hub keyboard and mouse worked after reconnecting on the installed release image.
- Bluetooth starts with the target tablet's own factory address and firmware. The owner's Bluetooth mouse worked after installing this release.
- Audio initialization has been updated. The owner played audio through the internal speakers after a fresh installation.
- GitHub Actions builds matching boot assets and a 32 GiB root image. The public download contains four image parts and the paired boot files. [Installation and recovery](docs/installation.md)

This release uses the existing ColorOS dual-boot layout. Reinstalling overwrites the Armada root filesystem. An existing EFI file can cause a preflight conflict. The screen can intermittently show corruption after waking. [Hardware status](docs/status.md)

## [ArmadaOS Rootfs Preview 1](https://github.com/Axiang-dev/oppo-pad-mini-linux/releases/tag/opd2515-rootfs-preview1)

- GitHub Actions built a 32 GiB ext4 root filesystem and four compressed download parts.
- The Windows and Agent installers supported matching split images, local assembly and device-specific firmware collection.

## [Agent preview](https://github.com/Axiang-dev/oppo-pad-mini-linux/releases/tag/opd2515-agent-preview1)

- Five assets supplied the EFI loader, kernel payload, device trees and system add-on.
- The local package used the tablet's own firmware, Bluetooth address and speaker calibration.
- A prepared OPD2515 booted Plasma from persistent storage and returned to ColorOS.

## Earlier source previews and diagnostics

The source previews documented local builds. The RAM-only display experiments are retained in the [experiment record](docs/experiments.md).
