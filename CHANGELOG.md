# Changelog

## [ArmadaOS Rootfs Preview 1](https://github.com/Axiang-dev/oppo-pad-mini-linux/releases/tag/opd2515-rootfs-preview1)

- GitHub Actions builds a 32 GiB ext4 rootfs and packages four compressed parts for download. See [availability and testing](docs/status.md).
- Windows and Agent installers support matching split images, local assembly and device-specific firmware collection.
- The [installation guide](docs/installation.md) explains dual boot, the limits of single-system installation and optional growth of the installed ext4 filesystem.

## [Agent preview](https://github.com/Axiang-dev/oppo-pad-mini-linux/releases/tag/opd2515-agent-preview1)

- Five assets supply the EFI loader, kernel payload, device trees and system add-on.
- The local package uses the tablet's own firmware, Bluetooth address and speaker calibration.
- A prepared OPD2515 booted Plasma from persistent storage and returned to ColorOS.

## Earlier source previews and diagnostics

The source previews documented local builds. The earliest RAM-only display
experiments are retained in the [experiment record](docs/experiments.md).
