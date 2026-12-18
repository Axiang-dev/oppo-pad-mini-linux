# OPD2515 #184 early boot assembly

This recipe builds a Linux newc initramfs on a Linux host. It does not read a
previous initramfs. Run the assembler as root to create the three console nodes.
It writes one archive and does not access disks on the tablet.

## Inputs

| Input | Source |
| --- | --- |
| Stock inputs | Run the [ColorOS collector](../../docs/opd2515-install-preparation.md) with `--speaker-calibration --root-partition`. It acquires the NXP DSP libraries, ACDB calibration and the target's Armada root partition UUID. |
| Main kernel modules | Unpack the installed modules from a complete build of the pinned #184 kernel. |
| Device modules | Provide the #184 device-override modules, plus `opd2515_splashfb.ko` and `opd2515-speaker-id.ko` from the matching kernel build. |
| Boot scripts and service configuration | Tracked under [sources](sources). The assembler substitutes the specific target root filesystem UUID. |
| Early userspace | Run the runtime build below. It downloads the exact BusyBox build, derives Mesa from the pinned Armada root, compiles the speaker topology and FastRPC, and compiles the static helpers. |

On Ubuntu 24.04, the runtime step requires an AArch64 GCC toolchain, Git, curl,
Python 3 with lzma, autoconf, automake, libtool, pkg-config, make, m4 and
alsa-utils. Configure APT with Ubuntu Noble ARM64 package indices, including
updates. The script downloads the pinned ARM64 link dependencies and a host
patchelf package without installing them.

```sh
bash armada/early-boot/build-runtime.sh PINNED_ARMADA_ROOT RUNTIME
sudo python3 armada/early-boot/build-initramfs.py \
  --modules KERNEL_MODULES --overrides DEVICE_MODULES --runtime RUNTIME \
  --stock PRIVATE_INPUTS --root-uuid ROOT_UUID --output INITRAMFS
```

Use the [source-to-package build entry](../../docs/opd2515-install-preparation.md)
to collect the stock ACDB, derive the speaker graph headers, build kernel modules
and assemble the runtime and root filesystem together.

The layout follows the verified #184 boot environment. The first test
reassembled it using freshly collected ColorOS firmware, modules from the
verified #184 build, and local copies of the previously verified runtime outputs.
The result was unpacked and compared with the reference. The member set, file
types, links, device nodes and payload bytes matched after accounting for text
line-ending normalization, the locally rebuilt NXP archive and its updated
checksum entry. The assembler produces the ramdisk. The release workflow needs to embed
it in the kernel, regenerate the matching EFI package and boot-test both files
together.

The assembler defaults to suppressing the USB root shell during boot and on
boot failure. Use `--diagnostic-console` for a local diagnostic image. The
boot scripts check the `armada-root` partition name, the locally collected
partition UUID and the filesystem UUID. The existing layout places it at
`/dev/sda17`.

## Package the kernel and EFI entry

Recompile the locked #184 kernel with the new initramfs and the locally
collected early firmware. Provide the uncompressed AArch64 `Image` and the
`MdePkg/Include` directory from [EDK II at commit 46548b1](https://github.com/tianocore/edk2/tree/46548b1adac82211d8d11da12dd914f41e7aa775).
The builder uses Clang and LLD.

```sh
python3 armada/early-boot/efi/build-boot-pair.py Image EDK2_MDEPKG_INCLUDE NEW_BOOT_DIRECTORY
```

The directory contains `NativeGh184Runtime.efi`, `NativeGh184Runtime.img` and
`SHA256SUMS`. The existing BDS layout loads the pair from `EFI/Armada` and also
requires the matching `NativeMulti.dtb`. The builder creates the Android-format
header in memory and computes the kernel CRC for the EFI binary.
Use `--entry-name NativeGh184Public` to generate a separate test entry and
matching image while keeping the currently verified entry available.

With the test kernel Image and the pinned public EDK II headers, this command
reproduced the installed image byte-for-byte. The EFI matched after normalizing
its PE build timestamp. One device booted the equivalent pair after a cold boot
and after switching back from ColorOS. The package command does not write the
device.
