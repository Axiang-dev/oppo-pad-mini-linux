# OPD2515 early boot assembly

This recipe builds a Linux newc initramfs on a Linux host. It does not read a
previous initramfs. Run the assembler as root to create the three console nodes.
It writes one archive and does not access disks on the tablet.

## Versioned lab entries

For an offline test alongside #188, package the **final** Image with its
matching embedded initramfs and the separate module tree for that build.
The #191 compile check omitted both. Starting with #192, CI also packages
the in-tree modules. The tablet still needs its own embedded initramfs
with the matching device overrides before generating the boot pair.

For the #193 batch, verify the unpacked module archive first. Run on a
Linux host with kmod. The check reads the archive's indexes and module
metadata without loading anything into the host kernel.

```sh
bash tests/check-armada-desktop-modules.sh UNPACKED_DIRECTORY 7.4.0-rc1-opd2515-maint9
```

```sh
python3 armada/early-boot/efi/build-boot-pair.py Image EDK2_MDEPKG_INCLUDE NEW_TEST_DIRECTORY \
  --entry-name NativeTest193 --radio-dtb-template NativeMulti.dtb
```

The name must include the positive build number. The loader embeds the
matching image path and CRC. Never rename a different EFI binary to create
an entry. Verify the resulting `NativeRadio.dtb` against the existing file
before sharing it with #188. Keep `ArmadaRoot.cfg` and all five radio files.
The command does not install modules, write the ESP or change menu defaults.
Keep any diagnostic console build local.

## Inputs

| Input | Source |
| --- | --- |
| Stock inputs | Run the [ColorOS collector](../../docs/opd2515-install-preparation.md) with `--speaker-calibration --root-partition`. It acquires the NXP DSP libraries, ACDB calibration and the target's Armada root partition UUID. |
| Main kernel modules | Unpack the installed modules from a complete build of the [pinned kernel](../opd2515-build.lock.json). |
| Device modules | Provide the matching device-override modules, plus `opd2515_splashfb.ko` and `opd2515-speaker-id.ko` from the matching kernel build. |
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

The `--efi-root-config --external-firmware` combination can assemble the
initramfs without `--stock`. With this variant, stage device-local resources
under `var/lib/opd2515/early-firmware` in the root filesystem, using the same
allowlist as the initramfs. The existing root binding must pass before these
files are verified and loaded from a read-only mount.

```sh
python3 armada/early-boot/initramfs_stock.py PRIVATE_INPUTS ROOTFS/var/lib/opd2515/early-firmware
```

The `NativeArmadaFw` variant retains kernel-linked QUP and Bluetooth firmware.

Set `OPD2515_EXTERNAL_RADIO=1` when running
`armada/build-opd2515-from-source.sh` to build the `NativeArmadaRadio`
candidate. The loader reads the five `Radio-*` files collected from the
target tablet and prepares an initramfs archive before Linux starts. The
installer checks and stages those files and `NativeRadio.dtb` alongside
the matching EFI pair. This path also uses `ArmadaRoot.cfg` and the firmware
staged in the root filesystem.

Set `OPD2515_EXTERNAL_SPEAKER=1` to build the `NativeArmadaLocal`
candidate with the same early firmware layout. Device staging derives
two speaker calibration files from the target tablet's ACDB data. ColorOS 16.0.10.500 supplied the tested files. The speaker service checks the files and
copies them to its runtime firmware directory. The APM module loads
them before opening the speaker graphs. The AMDB module retains the
registration used during normal playback and omits the optional silent
graph diagnostic.

The candidates have passed host build and archive checks. The runtime
calibration produced the same RX and TX DSP commands as the earlier
module in a host fixture. The device owner confirmed desktop startup,
touch input and internal speaker playback after installing
`NativeArmadaLocal` on the test tablet.

## Earlier Runtime and Public boot pairs

The Windows installer uses `NativeArmadaLocal.efi`. The commands below reproduce earlier variants.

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

## Offline EFI Stub experiment

The normal menu still hands off to a native loader. The optional
`NativeArmadaStub` target uses the [development kernel pin](../opd2515-candidate-kernel.json),
a separate `-efilab` module release, and the EFI memory map from an external
board tree. It skips EDK II, the native image wrapper and the second kernel
link. This is a separate experiment outside the paired Actions workflow.

On a Linux build host, use the pinned kernel checkout and the runtime from
this guide. Use new private output directories outside the repository.
These commands build local inputs only. See [the #197 lab results](../../docs/experiments.md#native-test-197) before considering any further tests.

```sh
sudo bash armada/early-boot/build-locked-kernel.sh "$kernel" - "$runtime" - - - "$boot" NativeArmadaStub
sudo sha256sum "$boot/result/SHA256SUMS"
```

Keep the printed index digest with the build. The optional staging step
requires the matching result, the verified split-tree menu directory and
the owner's local device package containing ArmadaRoot.cfg, the partition
reference, five Radio files and the local device addon. Never publish the
combined initrd or put it in the public image.

```sh
sudo python3 -B scripts/stage-armada-efi-stub.py --result "$boot/result" \
    --index "$index_digest" --menu "$menu" --package "$package" --output "$private_output"
```

The staging script writes a pending entry outside the loader tree. It
emits the modules separately from the EFI inputs. The private initrd
joins the two newc archives, with radio firmware first and the matching
early userspace second. The boot manager must provide the device tree via
the EFI configuration table and the initrd via LoadFile2. Kernel options
are fixed. The existing root identity checks still apply. An Android img
or a native kernel with a built-in tree cannot replace this lab Image.

Before considering a hardware trial, inspect the actual firmware memory
map, the low DMA range and the fixed ramoops region. The lab disables
ramoops writes and EFI runtime services. Verify space and the actual
filesystem identity separately. Never install the pending entry on its own.
