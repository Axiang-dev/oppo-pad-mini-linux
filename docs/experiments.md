# Experiment index

The raw local evidence archive contains serial captures, test scripts, build logs,
photographs, original partition images, and firmware. Those files are intentionally
excluded from Git because they can contain device identifiers, proprietary data,
or large build products.

This public index records decisions and durable conclusions. Local records remain
the source for detailed timing and raw output.

## Evidence classes

Every statement must identify one of these classes:

1. Direct device evidence
2. Controlled exclusion
3. Source-analysis conclusion
4. Unverified hypothesis
5. Corrected or superseded historical conclusion

See [evidence.md](evidence.md) for the current classification.

## ArmadaOS installer build verification

- CI host test: [run 50667014877](https://github.com/Axiang-dev/oppo-pad-mini-linux/actions/runs/50667014877)
  built commit `1905297a7d304ad6b18e9f4ba8df0c92b3015cc6` on Ubuntu 24.04 ARM64
  using `bash armada/build-opd2515-ci-rootfs.sh` and the
  [build lock](../armada/opd2515-build.lock.json). The release contains 15 assets
  with matching GitHub digests. The 32 GiB raw image SHA-256 is
  `5af5c9425af2eea19db443fbe8bc656f506392d8a21b4e94e3e0edd44c21ccd4`.
  The joined gzip SHA-256 is
  `e3f6f73b0186d1387a93fe40ff5b0f49b29527f78583891df15345761dc8c373`.
  No tablet partitions were written during this run.

- CI host test: [run 50661835795](https://github.com/Axiang-dev/oppo-pad-mini-linux/actions/runs/50661835795)
  fetched the 128 pinned OCI layers and the prebuilt device add-on on a
  GitHub ARM64 runner. The generic ext4 image passed e2fsck. Its four gzip
  parts reconstructed the expected raw SHA-256. The runner logged the
  checksums for the 32 GiB image and all four parts and did not publish it.
  The two earlier runs stopped at a Markdown lint error and a check for a
  speaker unit supplied at boot by the initramfs.
- Windows host test: the prebuilt path verified a synthetic 32 GiB image
  and rejected a damaged part. With a small image fixture, the Agent also
  collected 87 files from the test tablet's ColorOS and prepared the local
  bundle. A simulated ADB run confirmed the approval gate, base write and
  readback, followed by firmware verification and EFI installation. On
  ColorOS, a separate RAM-backed tar test preserved root ownership and the
  required file and directory modes. No tablet partition was written.
- Windows host test: `Install-Armada.cmd` delegates rootfs preparation and
  planning to the Agent. A simulated launcher run accepted the displayed
  PlanId on confirmation and stopped before Install on cancellation.
- Direct device evidence: a read-only GPT check verified the existing
  `userdata`, 512 MiB `armada-esp` and `armada-root` layout against its primary
  GPT CRC. The owner confirmed that ColorOS's locked report was obtained
  from a BDS boot option that changes the Android-reported state.
- Host test: the ARM64 Adreno plugin was rebuilt with the pinned Fedora SDK.
  The pinned Armada Qt runtime loaded its KDE plugin factory under QEMU.
- Host test: input and monitor staging populated a fresh rootfs fixture.
  All 12 Fcitx RPMs downloaded from Fedora matched their pinned hashes.
  Three large RPMs were fetched in ranges after a direct download timed out.
  The input units were enabled, and the copied monitor plugin matched the
  rebuilt artifact. This test did not boot the fixture or access a tablet partition.
- Host test: a fresh unpack of the 128 pinned OCI layers, the verified #184
  boot bundle, and the staged desktop components produced a full local
  installation package. The 32 GiB ext4 image passed e2fsck and matched the
  decompressed archive hash. A read-only image audit verified the desktop
  files and first-boot units. The Windows installer passed against simulated
  ADB and rejected both the simulated unixnu layout and a corrupted archive.
- Host test: the Windows launcher passed a prepared package to the installer
  and handled cancellation without requesting a write. The real WSL wrapper
  accepted a verified layout fixture and rejected an incompatible partition
  before package installation or downloads.
- Host test: the Armada KSystemStats daemon read simulated Adreno load and
  clock values through D-Bus before a plugin update, after it, and following
  rollback. This used the pinned userspace under QEMU and a synthetic sysfs.
- Host test: the early `NativeArmadaCfg` candidate used a data-only root configuration.
  One initramfs accepted distinct GPT and ext4 UUIDs from two fixture installs,
  and rejected invalid configurations. A local package matched the previous
  verified rootfs archive and passed Windows preflight with simulated ADB.
  GBL execution and cold boot of this candidate remain unverified.
- Host test: early Wi-Fi, Adreno and NXP speaker assets were moved out of the
  initramfs. Loading all 21 staged files from a read-only ext4 fixture restored
  the previous bytes and speaker checksums. Missing, changed and symlinked
  assets failed before copying. The `NativeArmadaFw` pair was built locally. This experiment did not include a device boot.
- Host test: `NativeArmadaRadio` was built from the pinned #184 source in a
  private WSL overlay with `CONFIG_EXTRA_FIRMWARE=""`. Its kernel Image
  contains none of the five complete stock QUP and Bluetooth files. The EFI
  archive routine reproduced the five input files byte-for-byte and rejected
  each missing or oversized file. The transformed device tree adds only the
  two Linux initrd address properties. No device boot was performed.
  Windows preflight passed with simulated ADB for this candidate and the
  existing `NativeArmadaCfg` package. The simulated unixnu layout was rejected.
  The kernel configuration SHA-256 is
  `9b54e5809381f7fb7109753a59fcfa2dddfb7ebe2a71a1712ddb9b4b80b6d08c`
  and the unwrapped Image SHA-256 is
  `48e3322c8d71237cf740a25b88c7cdc89e2684e77715a0e8ef36e0f4227c8b2e`.
- Host test: `NativeArmadaLocal` used the pinned #184 tree and rebuilt
  both speaker modules without ACDB headers. The previous header output
  stayed byte-identical. Compiled old and new APM grafts sent identical
  graph-open and configuration commands for RX and TX in a host
  harness. The new path rejected missing or malformed calibration
  files before opening a graph. The ext4 package fixture contained
  the two private calibration files and their checksums. The kernel
  configuration SHA-256 is
  `e1ba3c12fcb74b9a3aed4e5fc7c91b3249dd3ba68731d8a51b3a8ac934abd36b`
  and the unwrapped Image SHA-256 is
  `4acb9e4c75a13a71bcb40fe97ec14b07c2d5f020dbc22a16314001eb609e0298`.
- Device test: the complete `NativeArmadaLocal` desktop image was assembled
  from the pinned Armada OCI layers and the target tablet's ColorOS
  16.0.10.500 inputs. The Windows installer resumed the ADB transfer,
  verified both forms of the image before writing and matched the full
  32 GiB readback. The on-device ext4 check passed. The installer created
  `EFI/Armada` on the existing ESP and all installed boot files matched
  their checksums after remounting. ColorOS booted after installation,
  and the device owner then confirmed desktop startup, touch input and
  internal speaker playback with `NativeArmadaLocal`. The owner reported
  successful follow-up tests for unplugged cold boot, Bluetooth pairing
  and the return to ColorOS.
- Host test: the repository Agent workflow inspected a simulated OPD2515,
  invoked the expected WSL preparation profile, generated a write plan and
  reached the existing verified writer only for the approved plan ID.
  It stopped before a write for ambiguous devices, a renamed root partition,
  missing approval and a mismatched plan ID.
- Device test: the Agent inspected a rooted OPD2515 in ColorOS
  16.0.10.500 and generated a plan against the existing
  `NativeArmadaLocal` package. Android's shell integer comparison
  failed for the 149,464,002,560-byte root partition. Reusing the
  writer's awk capacity check fixed inspection. Plan verified the
  package and confirmed the installed EFI files matched. The live
  read-only collection also verified 87 firmware files. The plan
  stopped at owner approval.
- Host and device test: the prebuilt Agent route accepted all five pinned
  local Release files, collected the target tablet's firmware and prepared
  the local device bundle before a simulated WSL handoff. A modified EFI
  was rejected. The pinned OCI cache passed all 128 layer checks. The
  repeated image build ended during unpacking at the owner's direction.
  The full disk and boot results above apply to the earlier verified
  package. The five boot and support assets were published later in the Agent preview.
- Host test: a plugin-only update used the previously staged and rebuilt Adreno
  binaries. An interrupted activation left the old plugin in place and allowed
  retry. Rollback restored the original bytes. An incompatible board, changed
  runtime or user service, and corrupted bundle were rejected. Qt loaded both
  versions under QEMU with the pinned runtime. The desktop and the tablet were
  outside this test.

## Filesystem size selection

- Host tests for `scripts/grow-armada.py` covered valid size limits, cancellation,
  a changed partition identity, an out-of-range request and a readback mismatch.
  Run `python3 tests/test-grow-armada.py` to repeat the mocked checks.
- A separate Linux test used an anonymous 96 GiB sparse file, a 32 GiB ext4
  filesystem with 4096-byte blocks and e2fsprogs 1.47.0. Resizing to 25,165,824
  blocks preserved the UUID and passed `e2fsck -fn`. Mounted growth on OPD2515
  remains untested.

## Experiment history

| Range | Main question | Durable result |
|---|---|---|
| EXP-001 to EXP-016 | Can a vendor-GKI graft or minimal probe produce early boot evidence on the tested unit? | Several packaging and graft paths failed before reliable runtime evidence. These results motivated moving to a fixed mainline diagnostic tree instead of treating binary compatibility alone as success. |
| EXP-018 | Can a minimal RAM probe reach userspace and return to the bootloader? | The RAM probe established a repeatable early userspace and recovery-oriented test path. |
| EXP-019 | Can a mainline diagnostic display tree reach DRM/MSM and produce useful register evidence? | The diagnostic baseline became the reference tree for later display experiments. |
| EXP-020 to EXP-025 | Is the visible failure explained by panel callbacks, a single DSC packet-width field, or a stock PPS byte? | No single tested field or callback brought up output. EXP-023 is retained as a rejected packet-width experiment. |
| EXP-026 to EXP-036 | Do display clock ownership, GDSC, MDP, and VSYNC preservation fix the handoff? | Component clocks and splash-hold paths were observable, but the visible failure remained. These results separated resource preservation from final DSI/panel delivery. |
| EXP-037 to EXP-045 | Is controller reset, runtime suspend, or a generic MSM bind sequence the root cause? | The normal MDSS reset and runtime state changed error output, but no native frame reached the panel. |
| EXP-046 to EXP-050 | Is module binding or a specific panel-enable GPIO destroying the splash? | Module binding and panel-enable polarity matter. Holding all firmware GPIO levels is insufficient for native output. |
| EXP-051 to EXP-053 | Does preserving the panel while allowing a full native modeset plus MDSS reset expose the next boundary? | The native path reached atomic commit and generated frames. EXP-053 removed the prior SMMU, DSI FIFO, PLL, and vblank reports without visible display. |
| EXP-054 | Is default brightness missing after first native frame? | Reissuing the default brightness did not illuminate the panel. |
| EXP-055 | Do native test colors reach DPU interface sampling? | LM and INTF CRCs distinguish blue, red, and repeated blue. The search moved to DSI command, DSC, lanes, PHY, and XN254. |
| EXP-056 | Does source analysis confirm the compressed command packet geometry? | OPPO and mainline calculate the tested DSC slice and packet dimensions identically. Packet geometry is not the current primary fault. |
| EXP-057 | Does the DSI command MDP0 MISR sample the native frame stream? | Prepared and built. Hardware result pending. |

## Key tested closure

EXP-053 and subsequent no-flash reruns established a closure:

1. Boot the diagnostic Image.
2. Reach the RAM-only initramfs and USB ACM shell.
3. Load the native display modules without touching userdata.
4. Submit native blue, red, and blue frames.
5. Collect DPU, DSI, IRQ, and error evidence.
6. Request standard Fastboot through the diagnostic helper.
7. Restore the original boot image and verify recovery.

The closure does not imply that the boot partition is safe to write on another
unit or without a new owner authorization.

## Historical EXP-057 plan

The original plan for the RAM-only display experiment was to:

- enable DSI0 command MISR while command mode is active
- sample the control/enable state
- drive A/B/A native frames
- read the command MDP0 signature at each phase
- correlate with LM and INTF CRCs and the complete DSI error log
- return to standard Fastboot without a new partition write

Do not repeat EXP-023 packet-width change as the next variable. Do not combine
DSI MISR with DSC, PHY, GPIO, or brightness changes.
