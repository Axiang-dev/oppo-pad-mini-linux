# Firmware policy

No proprietary firmware or complete partition image is stored in this
repository.

A local developer may extract files from a legally obtained device image for
personal testing. `scripts/fetch-sources.sh` does not download vendor firmware.
The historical diagnostic tool `scripts/build-image.sh` requires a user-provided stock `boot_b` image solely
as the packaging shell for the verified image format.

Keep extracted firmware, stock or device-bound boot images, modem and DSP
images, partition backups, and device identity data on the owner's computer.
Record the source build and SHA-256 locally when selecting files for a test.
The prebuilt OPD2515 Linux boot files are separate Release assets. Their
manifest covers boot files and common Linux components. Each installation
adds firmware, calibration and device identity data from its own tablet in a
local package.

## Rootfs distribution

The [Armada license](https://github.com/armada-os/armada/blob/dfed5d61e344c473c6e3c654f4090d7f618f3a5a/LICENSE.md)
leaves third-party components under their own terms. The pinned build
[installs the ARM64 Steam client](https://github.com/armada-os/armada/blob/dfed5d61e344c473c6e3c654f4090d7f618f3a5a/build_files/30-install-steam-session.sh)
in the Armada home directory. The [upstream version file](https://github.com/armada-os/armada/blob/dfed5d61e344c473c6e3c654f4090d7f618f3a5a/packages/steam-bootstrap/BASE.env)
identifies client build `1788652215`.

The [Steam Subscriber Agreement](https://store.steampowered.com/subscriber_agreement/?l=english)
and [Valve's Steam Client terms](https://store.steampowered.com/steamos/download/?l=english&ver=steamdeck)
restrict redistribution. The project has no separate permission on record.
Keep this draft unpublished. For a public image, obtain permission or omit the
client and let users retrieve it directly from Valve. Review the remaining
bundled firmware licenses and source obligations before distribution.
Collecting OPD2515 files from ColorOS only handles the target tablet's own inputs.
