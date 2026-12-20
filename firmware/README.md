# Firmware policy

No proprietary firmware or complete partition image is stored in this
repository.

A local developer may extract files from a legally obtained device image for
personal testing. `scripts/fetch-sources.sh` does not download vendor firmware.
`scripts/build-image.sh` requires a user-provided stock `boot_b` image solely
as the packaging shell for the verified image format.

Keep extracted firmware, stock or device-bound boot images, modem and DSP
images, partition backups, and device identity data on the owner's computer.
Record the source build and SHA-256 locally when selecting files for a test.
The prebuilt OPD2515 Linux boot files are separate Release assets. Their
manifest covers boot files and common Linux components. Each installation
adds firmware, calibration and device identity data from its own tablet in a
local package.
