# ArmadaOS integration

A package assembled from the locked Armada OCI base and kernel #184 was
installed and verified on one OPD2515. The filesystem passed ext4 checks
and the full 32 GiB image readback matched the package. The test tablet booted
into Plasma, returned to ColorOS, and booted into Armada again.

See the [build baseline](OPD2515-BASELINE.md) for assembly and the
[local installation build](../docs/opd2515-install-preparation.md) for
collecting stock firmware and the device's Bluetooth address over ADB.
The [Chinese deployment checklist](../docs/armada-deployment-checklist.zh-CN.md)
lists the hardware checks and remaining work.
