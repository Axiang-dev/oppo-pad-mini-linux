# OPD2515 ArmadaOS status

[Install](installation.md) · [Hardware test record](armada-deployment-checklist.zh-CN.md) · [Build inputs](../armada/opd2515-build.lock.json)

## Preview 1 installation history

[Rootfs Preview 1](https://github.com/Axiang-dev/oppo-pad-mini-linux/releases/tag/opd2515-rootfs-preview1) includes four compressed rootfs parts, five boot and
support assets, and six checksum, version and build files.
[Actions run 50667014877](https://github.com/Axiang-dev/oppo-pad-mini-linux/actions/runs/50667014877)
verified all 15 digests. Preview 1 used boot assets from the Agent preview. The public split image passed a 32 GiB readback and EFI
verification on one OPD2515 with an existing GBL/BDS dual-boot layout. The
tablet's dedicated ESP started with an empty `EFI` directory. See the
[installation record](experiments.md#armadaos-installer-build-verification).

On the installed Preview 1 image, the owner reported a working desktop,
touch and Wi-Fi. Bluetooth and USB hub keyboard and mouse input failed in
that test. A direct PC cable did enumerate COM20, and the same hub
and input devices worked when the owner returned to ColorOS. The
working peripheral results below include earlier builds.
The separate `NativeArmadaFix.efi` test boot recovered a hub that was
already connected at startup and played audio through the internal speakers.
The [USB kernel fix](https://github.com/Axiang-dev/oppo-pad-mini-linux-kernel/commit/30fc5c7eaa16e29d24a9793c067c177f6d72bb9e)
is on the companion repository's main branch. Preview 1 still uses the
original build. On the separate test installation, the corrected
Bluetooth address helper restored controller power, and the owner paired
a gamepad and used its buttons. With the built-in UART driver, the
address service still timed out on reboot. The separate
`NativeArmadaBt.efi` candidate loads the UART driver after ArmadaOS can
read the installed firmware. It powered the adapter on at startup, and
the owner confirmed the Bluetooth mouse was usable immediately after
startup without manually toggling Bluetooth. An intermittent display issue on wake is
recorded in the [experiment log](experiments.md) and remains open.

## Preview 2 installation

[Rootfs Preview 2](https://github.com/Axiang-dev/oppo-pad-mini-linux/releases/tag/opd2515-rootfs-preview2) pairs the four image parts with the matching boot files.
The cloud-built image with USB, Bluetooth and speaker startup fixes
passed written-image readback and EFI verification on the OPD2515.
The installer populated the firmware, Bluetooth address and speaker
calibration collected from that tablet. On this installation, the owner
confirmed touch input, internal speaker playback and Bluetooth mouse
input. USB keyboard and mouse input worked and resumed after reconnecting
the hub. See the
[installation record](experiments.md#armadaos-installer-build-verification).

## Physical tablet results

| Area | Evidence |
| --- | --- |
| Boot | A local kernel #184 installation passed a 32 GiB readback, desktop startup, unplugged cold boot and return to ColorOS. The installer entry is `NativeArmadaLocal.efi`. |
| Display and input | Plasma, touch, brightness, volume and lock keys worked. Touch keyboard and physical English/Pinyin switching worked. |
| Connectivity | Wi-Fi, Bluetooth pairing, USB hub, mouse, keyboard and game controllers worked. One hub insertion needed reconnecting. |
| Graphics and memory | Adreno 829 load responds to window movement. Plasma showed CPU, GPU, approximately 10.38 GiB usable RAM and 8 GiB swap. |
| Audio and games | Speakers worked. Earlier desktop installations ran WRC 9 and Euro Truck Simulator 2. |
| Power | Basic charging and selected suspend cycles passed. Longer battery suspend and USB recovery have had failures. |

Results span multiple installations on one tablet. See the [experiment record](experiments.md)
for individual configurations and the [roadmap](roadmap.md) for open work.

## Earlier diagnostics

The [display investigation](display.md) and [diagnostic kernel](building.md)
document an earlier RAM-only build through EXP-057. Its black-screen findings apply
to that build. Preview 2 uses [kernel a47efd7](https://github.com/Axiang-dev/oppo-pad-mini-linux-kernel/tree/a47efd786f2fca32eeb7771b43ba9ebce229bb90).
