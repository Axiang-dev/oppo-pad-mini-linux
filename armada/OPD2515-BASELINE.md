# OPD2515 ArmadaOS rebuild baseline

The tested tablet reports Armada 44, build `20261109.dfed5d6`. Its OS build ID matches the pinned ARM64 OCI image. The tablet has device-specific system changes on top of that base. `opd2515-build.lock.json` records the image digest and the exact source commit used to rebuild kernel #184.

| Component | Current source of behavior |
| --- | --- |
| Base userspace | Armada OCI image from the lock file. The original project assembles it with `work/stage5/assemble-rootfs.sh` and prepares device files with `work/stage5/prepare-rootfs-v2.sh`. |
| Early boot | The verified EFI entry starts the #184 kernel and initramfs, then mounts the existing ext4 `armada-root`. The existing BDS and Android boot path are part of the tested setup. |
| Touch and Wi-Fi | The initramfs stages helpers and generates `opd2515-armada-touch.service` and `opd2515-armada-wifi.service` under `/run/systemd/system`. Sources in the original project include `work/stage5/boot-armada.sh` and `work/stage5/load-armada-wifi.sh`. |
| Speaker | The boot-time `/usr` overlay supplies the speaker service and its assets. The service is active on the tablet even though its unit file is listed as disabled. Preserve how it is started when reconstructing the image. |
| Persistent device services | Power telemetry, USB OTG sleep inhibition, Bluetooth address setup, Turnip, xpad and PlayStation helpers have units under `/etc/systemd/system`. Their published configuration must be reconstructed from project sources and safe defaults. |
| System features | The tablet has an 8 GiB swap file and installed Fcitx packages. Locale, input methods and swap initialization belong to system staging. |

On the current test boot, `armada-guestos.service` and `steamos-manager.service` report failed status. Game behavior and the cause of these failures require separate verification. The desktop, touch, sound, Wi-Fi and Adreno 829 passed the GitHub-source kernel boot test.

In a follow-up test on the existing root filesystem, a USB hub keyboard and a
2.4 GHz controller worked after reconnecting the hub. Physical-keyboard
English/Pinyin switching worked. The Bluetooth controller's browser mapping
also matched the buttons. One earlier hub insertion failed for an undetermined
reason. The existing OTG module was active during the successful test, so the
module staged from the rebuilt kernel still needs a fresh-image test.

The first clean installation passed the external USB checks and exposed a
missing ADSP firmware stage. After integrating the required ADSP files,
a subsequent independent build passed the full partition SHA-256 readback,
ext4 checks and a desktop boot. The same tablet returned to ColorOS and
then re-entered Armada through BDS. The active swap file was confirmed at
8 GiB in both the kernel and the KDE sensor service.

The [local installation build](../docs/opd2515-install-preparation.md) collects
stock firmware and the factory Bluetooth address from the target tablet.
It can also generate the EFI pair and early userspace from pinned sources.
That path uses `NativeMulti.dtb` from the verified BDS layout and derives the
speaker headers from the target's ColorOS calibration file.

## Unpack the pinned OCI base

On Linux, run the script with Python 3.11 or later and umoci. Provide the cached raw manifest and layer blobs, plus the original configuration blob referenced by the manifest.

```sh
sudo python3 armada/unpack-rootfs.py OCI_CACHE RAW_CONFIG NEW_OUTPUT
```

The script verifies the manifest, configuration and each layer against their OCI digests. umoci applies the layers in manifest order, including OCI whiteouts, and places the base filesystem in `NEW_OUTPUT/bundle/rootfs`. Keep the cache available while accessing the OCI layout in `NEW_OUTPUT/oci`. The unpacked filesystem can be used independently of that layout.

## Stage the verified kernel modules into a rootfs copy

Provide a separate copy of the unpacked filesystem and the artifact directory from a complete local #184 build. The directory contains the kernel module archive and its SHA-256 manifest.

```sh
sudo bash armada/stage-opd2515-modules.sh ROOTFS_COPY KERNEL_ARTIFACT_DIR
```

The script installs the distribution-layout module tree, regenerates its dependency metadata and enables the OPD2515 power telemetry, OTG sleep inhibitor and controller services. The OTG loader checks the connector description and probes the temperature provider before enabling the tested UCSI mode. This staging step selects the newly built modules through modprobe. The previous device installation used some separately staged module copies, so the assembled system requires a fresh hardware regression test after the remaining boot and userspace assets are included.

The module stage also skips boot-time controller-type selection on OPD2515.
The tablet has no integrated gamepad, and the upstream service otherwise waits
for an InputPlumber composite device ahead of the display manager. InputPlumber
and the external controller drivers remain available.

## Stage the bilingual input configuration

Use `-` to download the Fedora 44 ARM64 and noarch RPMs listed in
`device-config/input/fcitx-rpms.SHA256SUMS`, or supply an existing cache.

```sh
sudo bash armada/stage-opd2515-input.sh ROOTFS_COPY -
```

To keep the downloaded RPMs for later builds, fetch them into a cache and pass
that directory as `RPM_CACHE`.

```sh
python3 armada/fetch-fedora-rpms.py armada/device-config/input/fcitx-rpms.SHA256SUMS NEW_RPM_CACHE
```

The stage configures the existing Armada account with Plasma Keyboard for English and Simplified Chinese touch input. A user service selects Fcitx Pinyin when a physical keyboard is detected. The system service uses the checksummed RPMs at first boot on the target. The tested build checks Fedora package signatures offline with rpmkeys and runs an RPM transaction test against the pinned root filesystem before staging. The committed files include the checksums and configuration. The package cache is a local input.

## Stage the locally extracted ADSP firmware

Supply the verified OPD2515 ADSP split firmware, including `adsp.mdt`,
`adsp_dtb.mdt`, the associated segment files and their `SHA256SUMS` manifest.
Use the firmware extracted from the device's matched stock build.

```sh
sudo bash armada/stage-opd2515-adsp.sh ROOTFS_COPY LOCAL_ADSP_FIRMWARE
```

The script verifies the local firmware and the installed copies under
`usr/lib/firmware/qcom/opd2515`. Keep the firmware outside the public repository.

## Stage the disk swap configuration

```sh
sudo bash armada/stage-opd2515-swap.sh ROOTFS_COPY
```

This sets the stock `zram0` configuration to zero and enables a systemd swap
unit. The unit allocates the 8 GiB swap file on the target ext4 filesystem at
first boot and checks existing files before reusing them. Leave enough free
space in the target root filesystem. The installation image carries the units
and helper script. The swap file is allocated on the device.

## Build the OPD2515 installation package

Run on Linux with Python 3.11+, umoci, cpio, Git, the kmod utilities, systemd,
binutils and e2fsprogs. Provide fresh work and output directories on filesystems
with room for the unpacked tree and the 32 GiB image. On WSL, use its native
Linux filesystem for both directories to avoid slow per-file I/O to Windows.

```sh
sudo bash armada/build-opd2515-package.sh \
  OCI_CACHE RAW_CONFIG VERIFIED_BOOT STOCK_FIRMWARE ADSP_FIRMWARE RPM_CACHE \
  MONITOR_ASSETS BT_ADDRESS_FILE ROOT_UUID NEW_WORK NEW_OUTPUT
```

`VERIFIED_BOOT` is the #184 build directory with the locked source checkout at
`linux-clean`, the rebuilt ramdisk at `inputs/rebuilt-autonomous.cpio` and the
EFI, kernel payload, module archive and checksums in `result`. The script checks
the checkout revision and the root UUID expected by that ramdisk. `STOCK_FIRMWARE`
contains the extracted `vendor` and `odm` trees. `BT_ADDRESS_FILE` contains the
target device's factory Bluetooth address. Keep private inputs and the resulting
device-specific image in local storage.

The build verifies and unpacks the locked OCI image, applies the OPD2515 stages,
and writes `NativeGh184.efi`, `NativeGh184.img`, `armada-root.ext4` and
`SHA256SUMS` to the output directory. The boot build and local input acquisition
remain separate prerequisites. The command runs filesystem checks and does not
write to a tablet.

If the build reached image creation and stopped there, keep the assembled tree
and retry packaging into a new output directory.

```sh
sudo bash armada/pack-opd2515-rootfs.sh NEW_WORK/bundle/rootfs VERIFIED_BOOT ROOT_UUID NEW_OUTPUT
```

### Build and stage the monitor plugin

Set `MONITOR_ASSETS` to `-` to build the [Adreno plugin](system-monitor/) with
the Fedora 44 development RPMs pinned in `system-monitor/sdk-rpms.SHA256SUMS`
and the runtime libraries in the locked Armada root filesystem. On x86-64,
the builder uses `aarch64-linux-gnu-g++` and `qemu-aarch64-static`.
It also requires Python 3.11+, curl, bsdtar and readelf.

```sh
bash armada/build-opd2515-monitor.sh ROOTFS_COPY - monitor-build
```

The standalone builder also accepts a local SDK RPM cache in place of `-`.
Pass `monitor-build` as `MONITOR_ASSETS` to reuse that output. The staging step
verifies the checksum and AArch64 binary and adds a Plasma user-service override.
KDE's packaged
Overview and History pages keep the normal CPU, physical memory and swap sensors.
The plugin supplies the missing Adreno usage sensor and exposes core frequency.
The KDE service uses its packaged plugin when the kernel lacks the GPU load node.

### Prepare a local plugin update

Provide the previous verified monitor output and its replacement, both with
their original `SHA256SUMS`. The updater accepts the previous plugin specified
in the bundle and the existing Armada monitor service configuration.

```sh
python3 armada/system-monitor/monitor-update.py prepare \
  PREVIOUS_MONITOR_BUILD NEW_MONITOR_BUILD armada/device-config/90-opd2515-adreno.conf NEW_UPDATE_DIRECTORY
```

For local validation, pass this directory to the desktop user. The updater
checks the board, library versions and installed plugin before replacing the
file. It retains the old bytes for rollback across interruptions or repeated
attempts.
