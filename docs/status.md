# OPD2515 ArmadaOS status

[Install](installation.md) · [Hardware test record](armada-deployment-checklist.zh-CN.md) · [Build inputs](../armada/opd2515-build.lock.json)

## Download availability

[Rootfs Preview 1](https://github.com/Axiang-dev/oppo-pad-mini-linux/releases/tag/opd2515-rootfs-preview1) includes four compressed rootfs parts, five boot and
support assets, and six checksum, version and build files.
[Actions run 50667014877](https://github.com/Axiang-dev/oppo-pad-mini-linux/actions/runs/50667014877)
verified all 15 digests. The Windows installer uses the [pinned assets](../armada/opd2515-release-assets.json)
from the Agent preview. The split-image installation has host test coverage only.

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
to that build. ArmadaOS uses the [companion kernel](https://github.com/Axiang-dev/oppo-pad-mini-linux-kernel/tree/970684e50fa7b50a3f801163c8a18fb595e85c54).
