# Current status

For ArmadaOS #184 and its device tests, see the
[build baseline](../armada/OPD2515-BASELINE.md) and
[deployment checklist](armada-deployment-checklist.zh-CN.md).

## ArmadaOS installation

[Run 50667014877](https://github.com/Axiang-dev/oppo-pad-mini-linux/actions/runs/50667014877)
uploaded all 15 files for `opd2515-rootfs-preview1` to a Release draft and
verified their digests. The draft remains unpublished pending
[third-party redistribution review](../firmware/README.md). The public Agent
preview supplies the boot files and device support package only.

The GitHub ARM64 workflow built the generic 32 GiB Armada rootfs in
[run 50661835795](https://github.com/Axiang-dev/oppo-pad-mini-linux/actions/runs/50661835795).
Four gzip parts passed the ext4 check and decompressed SHA-256 verification.
The image remains a build candidate. The Windows prebuilt preparation path
joins those parts and prepares the locally collected firmware for installation
in ColorOS after the root image readback. Hardware validation of that path is pending.
The revised installation guides describe the existing dual-boot layout and
the read-only GBL/BDS checks. First-time GPT changes and a Linux-only layout
remain outside the tested installer.

The local installer build can fetch pinned Fedora RPMs and compile the Adreno
monitor plugin against the pinned Armada userspace. A freshly assembled local
installation package passed filesystem and archive checks and Windows
preflight with simulated ADB. The installer still needs a full hardware run
on its final image.

The Windows installer preview can start local package preparation in Ubuntu
24.04 WSL and pass the result to the installer after preflight. A complete
run starting with a fresh WSL environment and ending with a tablet installation
remains pending.

The prebuilt boot candidate reads the root binding from the existing Armada
EFI partition. Its initramfs loads 21 locally staged Wi-Fi, Adreno and NXP
files from the verified root filesystem. Read-only loading and retries
passed on a host fixture. The newer `NativeArmadaRadio` candidate also
builds without five previously kernel-linked QUP and Bluetooth files.
The loader assembles an early firmware archive from the installation's
local files. The `NativeArmadaLocal` candidate also builds the two speaker
modules without local ACDB headers. Device staging puts the calibration
files in the root filesystem and the speaker driver loads them at runtime.
Host tests covered equivalence of RX and TX configuration commands. The
complete image passed a Windows installation on one tablet, including
32 GiB readback and EFI file verification. The device owner confirmed
desktop startup, touch input and internal speaker playback with
`NativeArmadaLocal`. The owner then reported that unplugged cold boot,
Bluetooth pairing and returning to ColorOS passed.

The README provides a repository-based AI installation workflow.
Its Windows entry checks the existing ColorOS layout and reports a
package- and device-specific write plan. The prebuilt preparation path
verified five local Release files and prepared the target tablet's local
firmware bundle. The source build remains available for maintainers. On the test tablet,
`Inspect` and `Plan` passed from ColorOS 16.0.10.500 using the previously
installed package. Live firmware collection also passed. Simulated ADB and
WSL covered preparation, the approved write path and rejection of missing
or mismatched approval. Preparing directly from published Release files
and completing a flash through the Agent remain pending.

An in-place Adreno plugin update and rollback passed host tests on the pinned
userspace. A hardware update test of the Plasma session is pending.

## Historical RAM-only diagnostic baseline

The following sections describe the device as of 2026-11-26.

### Summary

The mainline diagnostic kernel reaches a RAM-only initramfs on OPD2515 and exposes a USB ACM console. The DRM/MSM stack binds to the display controller, and DPU LM and INTF signatures distinguish test frames. The internal XN254 panel remains dark after the bootloader handoff.

The current failure boundary spans the path from the DPU interface through the DSI command engine and DSC stream, lane PHY transmission, panel reception, and the panel illumination path. EXP-057 was built to inspect the DSI command MDP0 signature. It has not run on hardware.

At this stage, the project only had a RAM-based diagnostic image. The tested device was recovered to its original software after experiments.

### Support matrix

| Function | Status | Evidence and limitation |
|---|---|---|
| Bootloader | Working | Unlock, Fastboot enumeration, `boot_b` write, reboot, and restoration were exercised on the tested unit. |
| Linux kernel boot | Partial | The patched mainline kernel reaches a RAM initramfs and USB shell. A persistent distribution boot has not been validated. |
| CPU | Working | The diagnostic kernel reaches userspace on the target SoC. Stress and frequency policy are unverified. |
| Memory | Working | The target memory map supports the diagnostic boot. Long-running stress and suspend behavior are unverified. |
| UFS | Partial | Storage resources initialize in the diagnostic path. A supported root filesystem installation has not been validated. |
| Display | Broken | The firmware splash remains visible until native handoff, then the internal panel turns black. |
| DPU | Partial | LM and INTF CRCs distinguish blue, red, and repeated blue frames. The final visible path is not working. |
| MIPI DSI | Partial | The command controller is enabled with four lanes and produces plausible register state. Physical delivery to the panel is unproven. |
| DSC | Partial | Calculated packet width and command-stream fields match the vendor source path. Panel decode and visible output fail. |
| Touchscreen | WIP | Goodix GT9966 is identified in the vendor device tree. A mainline input stack has not been validated. |
| Adreno GPU | Blocked | The target GPU catalog and GMU firmware support are incomplete for the selected mainline baseline. |
| OpenGL | Blocked | Hardware acceleration is blocked by the GPU bring-up. |
| Vulkan | Blocked | Hardware acceleration is blocked by the GPU bring-up. |
| Wi-Fi | Not Tested | No mainline connectivity result exists for WCN7750. |
| Bluetooth | Not Tested | No mainline connectivity result exists for the target WCN7750 integration. |
| USB | Partial | Device-mode USB ACM is working. Host mode, power delivery, and gamepad behavior are unverified. |
| Audio | Not Tested | No end-to-end mainline playback or capture result exists. |
| Battery | Not Tested | No supported mainline battery reporting result exists. |
| Charging | Not Tested | Proprietary charging and protection stacks have not been replaced or validated. |
| Thermal management | Not Tested | No mainline thermal policy acceptance result exists. |
| Suspend and resume | Not Tested | No repeated suspend cycle has been validated. |
| Desktop environment | Blocked | Native display and GPU support are prerequisites. |
| Steam | Not Tested | No Linux userspace platform has reached a usable device state. |
| Gamescope | Not Tested | Native display and GPU support are prerequisites. |
| FEX | Not Tested | No usable Armada userspace has been validated. |
| Proton | Not Tested | No usable Armada userspace has been validated. |

### Display boundary at this stage

The strongest positive data point is the DPU INTF CRC. It proves that distinguishable native test frames reach the DPU interface sampling point. It does not prove that DSI packets reach the panel, that the panel decodes the stream, or that the illumination path is active.

The current line of investigation is:

```text
DPU INTF
  -> DSI command MDP0 and DSC stream
  -> DSI lanes and PHY
  -> XN254 receiver and decoder
  -> panel illumination
```

### Next step at this stage

Run EXP-057 from a non-flashing boot path and verify that DSI command MISR is enabled and readable. The result will determine whether the working search moves below DPU INTF or returns to the controller enable and capture path.

Do not repeat the rejected packet-width change from EXP-023. Do not change DSC, PHY, brightness, and GPIO behavior together.
