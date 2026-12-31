# Experiment index

The raw local evidence archive contains serial captures, test scripts, build logs,
photographs, original partition images, and firmware. Those files are intentionally
excluded from Git because they can contain device identifiers, proprietary data,
or large build products.

## Assisted first-boot preferences

The Skill binds optional files to the device add-on manifest before the tagged Agent derives its PlanId. Offline tests covered smaller partitions, changed packages, incomplete options, untouched device data and password login staging. Two temporary unmounted ext4 files grew from 32 GiB to 96 and 192 GiB. Both passed dumpe2fs sizing and e2fsck -fn. A synthetic package extracted with BusyBox passed all seven file hashes. Hardware login, first boot and a complete reinstall remain untested.

## Storage selection and USB login

The development root uses an explicit first-boot size file. A new image defaults to the previous max setting when staged without a preference. Service staging preserves existing choices. Unit tests checked invalid values and changes of identity, 96 GiB and the partition maximum, and avoiding a second resize. A separate on-demand agetty unit requests normal account authentication. A Linux pseudo-terminal reached its login prompt without submitting credentials. No automatic login, device write, USB login on hardware or hardware resize was tested in this change.

## Native test 203

The installed diagnostic pair kept the #202 module release. After remount and readback, the #202 EFI pair was removed. Sixteen macOS files remained unchanged. Serial checks showed wlan0 connected with the combined firmware path intact. The speaker service was active. Listening and repeated cold boots remain separate checks.

[Independent build notes](opd2515-203.zh-CN.md) record the locked source revisions, 317 upstream patches, explicit final link, runtime inputs and output hashes. Both USB console modes packaged successfully. The rebuilt files have not been flashed.

## Preview 2 assisted install

On 2026-12-31 the Windows runner fetched the 13 allowlisted files at 43483aae0c58b9b1ba29db05f44061cdc0bd73a6 and verified their SHA-256 values. A simulated read-only ADB executable passed Inspect through the actual tagged PowerShell Agent. Offline tests exercise missing and corrupt files, wrong layouts, changed plans and incomplete readbacks. No device write or physical first boot was tested. The upstream stable and latest ARM64 manifest digests matched the existing desktop lock. Keep the Preview 2 image and Windows Agent together.

This public index records decisions and durable conclusions. Local records remain
the source for detailed timing and raw output.

## Native test 202

On #202 the speaker card registered but graph 18 and 19 opens failed. After releasing audio clients and reinitializing the speaker service, PCM was running and the owner confirmed Firefox playback. Volume feedback is a separate check. A Wi-Fi retry had changed the shared firmware path. Preserve the speaker service's combined tree on retries. The causal link remains unverified.

Serial confirmed #202 and Plasma with Adreno 829 at 144 Hz. The initial ath12k insertion lacked qcom_serial_number. Restarting Wi-Fi after socinfo loaded restored connectivity. The early loader fix passed offline checks with both #200 and #202 drivers. Repack and verify a fresh boot before marking Wi-Fi fixed.

On #201 the last visible line announced the impending Linux handoff.
The message precedes ExitBootServices and cannot establish where execution
stopped. No ACM port appeared. The 7.4 Qualcomm DWC3 wrapper depends on
TYPEC. Both resolved to modules missing from the initramfs. Its init
waits for the USB device controller before reaching the root filesystem.
A partial retained log contained an SMMU timeout and SCMI errors. It
did not identify the running build or confirm that init started.

For #202 use the [7.4 preparation script](../scripts/prepare-opd2515-74.py)
at 89eb852 and the #201 build procedure below with build 202, suffix
`-opd2515-74lab2` and NativeTest202. The added guard rejected the old
configuration and accepted the new one. Both Type-C and dwc3-qcom
appear in modules.builtin. The 17 offline lookups resolved to 41 objects.
The config and cpio extracted from Image matched the build inputs.

| Artifact | SHA-256 |
| --- | --- |
| Config | `b6575394ea8c46aa52846aa03f2e41629a6789dd6cf804695d42cd96523de217` |
| Cpio | `eefb528a027a25c84de3612dc3cbca6061af4e7ef68439bae281d55a53cabfbb` |
| NativeTest202.efi | `54c71551801fca8626d55a2e766dee8d8a3ba42606c935f89b08198a558d06e4` |
| NativeTest202.img | `439e1609fbc61d5fe0e1e7bf249055706d4c574eab00bf37c02f286731186424` |
| Modules | `533a370e8ce355be0a1659f50b35e92ca572ab84bd379303f851fa0b66f51ebb` |

After a directory rehearsal and owner authorization, ColorOS installed
1,783 files in the separate lab2 module directory on sda17 and the pair
on sda16. The menu changed last. Only after remounted readback of all
1,785 files plus the menu did the two old #201 boot files get removed.
The final ESP had 31 files including 16 unchanged macOS files. Staging
was removed. Normal Boot remains available for ColorOS.

## Native test 201

**Local Linux 7.4 build.** The default build locks stay unchanged. [System ea0d6a8](https://github.com/Axiang-dev/oppo-pad-mini-linux/commit/ea0d6a83eba3f864beecbbdfad18d76a58f6c2f9)
assembled the original Linux 7.4 tarball (SHA-256
`59e4a4492710120c2bbbb4308a230137d40e5c3addfda656ef443153f02c5db6`),
the 317-patch Armada series at `5fe5bafb3743eef51ed72998622ef484412b497c`
and 144 local paths from kernel `68c0ef3bcb20f662bcf0d2f72a6eced5a901dfd1`.
This tree includes changes from the Qualcomm baseline only where carried
by the board delta. Unchanged Qualcomm dependencies still need hardware
checks. To reproduce the source and the compile-only build on Linux,
use the matching Git checkout, tarball and Armada packages/kernel directory.

```sh
python3 -B scripts/prepare-opd2515-74.py --kernel "$kernel" \
  --archive "$archive" --package "$package" --output "$tree"
python3 -B armada/compat-7.4/check-uart.py "$tree/drivers/tty/serial/qcom_geni_serial.c"
JOBS=8 bash "$tree/tools/opd2515/build-ci.sh" "$out"
```

The full build caught a DWC3 call with a missing clock selector argument.
The tablet now explicitly requests UTMI only when the restore check
requires it. The external module preparation skips already applied Wi-Fi
and AudioReach series. The adjusted speaker patch reuses the new 32-bit
audio path and keeps the tablet's delayed DSP readiness query.
The compiler reported a missing prior prototype for
`wcd939x_usbss_audio_config`. Linking succeeded with this warning.

The compile-only stage built 1,773 modules. All 17 offline module
requests resolved to 42 objects. Nine separately built runtime modules
matched the release. The board check found six Bluetooth supplies, five
shared with Wi-Fi. All 320 simulated UART cases passed.

For the private diagnostic pair follow the [native procedure](#native-test-196)
using the assembled tree, `7.4.0-opd2515-74lab1`, the stripped
in-tree modules, the device calibration patch applied after the external
staging step and all nine companion modules. Set `KBUILD_BUILD_VERSION=201`
for the final Image link and use `--entry-name NativeTest201`. The first
compile-only Image lacks the diagnostic initramfs. Keep the diagnostic
console out of public distributions. No automatic update edge from #200
is enabled.

| Local diagnostic output | SHA-256 |
| --- | --- |
| Final config | `088fdcadc17ac8d62263291d5a6250e12bea25b3868bb49a419fa8d01e5c04bb` |
| Embedded cpio | `c5187ba22b08fbd02bde07f01d50cab9238c85ab755e484b4b153aefe16c94f0` |
| NativeTest201.efi | `97a5af97fd895b0e41627f8d17a4672767e911ed0447612869e9089299e6888a` |
| NativeTest201.img | `35d57306f57c66fd89e4fe035609ff8455e5428b24c8756f82e00f46bede16f6` |
| NativeRadio.dtb | `ff9bd9c76ed3e63fb4957e2641d4c5425027bc5da4113742f3c3e6bf3d61dc7f` |
| Module archive | `0994c485d093757a4011a982f0e0539db4a2b741a3fd8fec14403365bed28470` |

The final image contains the expected board exactly once. The embedded
cpio matched the build input and the EFI loader references the correct
image, radio DTB and five external firmware paths. The following installation was a separate authorized operation.

### Native 201 installation

ColorOS installed the 12,800-byte EFI loader and 87,830,528-byte
image on sda16, and 1,786 module files and indexes under the separate
`7.4.0-opd2515-74lab1` directory on sda17. The Armada menu switched
last. All 1,788 payload files and the menu verified after remount.
Only then were NativeTest200.efi and NativeTest200.img removed.
A final read-only remount verified the payload and the complete ESP
inventory, including all 16 unchanged macOS files. Staging was removed.
Use Normal Boot for ColorOS. Returning to #200 requires restoring its
pair and menu. The maint16 modules remain installed.

## USB keyboard on 200

The owner confirmed keyboard input. Firmware acknowledged host power
at 253.33 s. Linux enumerated the hub, keyboard and receiver using xHCI
and generic HID. A separate device on 1-1.3 failed its configuration
descriptor read with -32 before HID binding. Its identity remains unknown.
After unplug at 348.94 s firmware acknowledged power off at 348.97 s.
The host buses deregistered. Reconnecting the PC restored configured
device mode and the serial console. This covers one cycle only.

## Turnip on 200 and Linux 7.4 conflict rehearsal

On the tablet the old helper selected WinNative globally. The Devel
manifest matched the expected data but retained four-space indentation.
The [new helper](../armada/device-config/turnip-proton.py) accepts that
exact serialization without rewriting it, rejects the unsupported Stable
build, validates the library header and checks its digest at launch.
Explicit user settings still take precedence.

A temporary ARM Proton policy on #200 selected Devel for Alien Swarm
(630) and WinNative for WRC 9 (1267540). Both game processes mapped the
requested host driver. The owner reported normal gameplay. Two-second
GPU counter deltas were 571,675,605 ns and 2,030,685,665 ns respectively.
These counters do not measure FPS. The WRC 9 configuration specified
2520 × 1680 and 144 Hz. The frame sampling window lost focus, so no
race FPS is reported. In Steam Linux Runtime 4 a damaged test manifest
caused fallback to Devel and a successful 45-frame Vulkan cube run.
Removing both choices left discovery alone. Restoring the test files
restored WinNative. The original Proton files matched after unmounting
both temporary overrides.

With the owner's approval ColorOS then replaced only the helper at
`/etc/opd2515/turnip-proton.py` on sda17. A fresh read-only mount
confirmed root ownership, mode 0644 and SHA-256
`71707f5b7ae933bc42d9185c1d2013bef74d8608d2fb6cc2763d51f47bd4c7b7`.
After reboot the path watcher was active and the service exited successfully.\nThe generated settings matched the new template. Devel was the default,\nwith Devel and WinNative both available and two library digests.\nThe archived #197 helper preserves the existing #197–200 upgrade plans.

For the [kernel comparison](opd2515-kernel-delta.zh-CN.md), all 317
Armada patches replayed before the separate 26-hunk board patch.
All five outputs matched the expected hashes. Four ARM64 objects built
against the prepared #200 kernel tree including the shared Bluetooth
header. The host tested 320 synthetic GENI suspend and resume cases.
The full 7.4 kernel has not been linked or booted. No kernel or EFI
changes were deployed in this test.

## Native test 200

### Build and changes

[Kernel #200](https://github.com/Axiang-dev/oppo-pad-mini-linux-kernel/commit/68c0ef3bcb20f662bcf0d2f72a6eced5a901dfd1)
uses `7.4.0-rc1-opd2515-maint16` and [system 395f12b](https://github.com/Axiang-dev/oppo-pad-mini-linux/commit/395f12bc501e70defc00a16ad177f9c0894366f7).
Follow the [native #196 procedure](#native-test-196) with build number
200, the maint16 release, updated diagnostic initramfs and entry
`NativeTest200`. The Ubuntu ARM64 cross-build reused the #199 output
directory. A hangup interrupted the final link. Resuming at the Image
target reused the verified modules and cpio. The extracted config and
embedded initramfs matched. The menu and built-in board DTBs matched.
The radio supply check and 17 module lookups covering 41 objects passed.

The #198 control had restored seven DPU files and the DSI PHY from
#195. Its generic tear-check writes no longer matched the Qualcomm
baseline. #200 restores the #197 versions of the seven DPU files,
removes the old interrupt probes and keeps the #199 DSI PHY and panel
waits. `python3 -B tests/check-dpu-te.py "$kernel"` matched the tablet
writes to #195 and the generic writes to the baseline in eight synthetic
modes. This register comparison cannot establish a clean image.

The [startup helper](../armada/early-boot/sources/bin/armada-mesa)
now indexes one verified Gallium SONAME before SDDM using
`ldconfig -X`. Both boot modes keep the packaged KWin and its scheduling
capability. The files in the system library directory stay replaceable.
A new [loader fragment](../armada/stage-opd2515-profile.py) covers
ordinary cache rebuilds. The cache is system-wide and can retain a
reference to the runtime directory across reboot. The helper skips a
different Mesa digest. [The ARM64 loader test](../tests/check-mesa-loader.sh)
used QEMU, the pinned loader and EGL library, read-only /usr and a
temporary cache. With no library environment override it found the
corrected file after startup and cache regeneration. With the directory
absent it used the system library both before and after regeneration.
This tests dependency resolution. Live rendering, scheduling and package
replacement require separate observations.

The diagnostic build also includes the [gesture fix](#selection-after-a-three-finger-swipe).
The [Gamescope session](../armada/device-config/opd2515-gamescope-session)
now detects incomplete display replies even when a timed-out read
retains part of the reply. The offline test covers normal launch,
incomplete replies, shutdown, overrides and failed return requests.
The profile builder migrates only the exact old session. A fresh layer
and a second pass over the same offline Armada base preserved KWin and
the installed Gallium. The upstream power daemon and menu tests used
fake clock files and bus calls. All three profiles resumed their limits.
The manual 590 MHz request resolved to 589 MHz and automatic mode
restored the 195–1,225 MHz range. PRIME selection, per-game overrides
and stale exit handling used simulated events.

| Local artifact | SHA-256 |
| --- | --- |
| Resolved config | `5d9c84f72e999f5f8432b4781d45bbdfdff9c3635fb84d7fdc401f11715c5890` |
| Diagnostic cpio | `17033918a0ad8e70d91e6b6dd12ce0e916621f09d2101c70b878cf5bec268715` |
| NativeTest200.efi | `e95d9ea23828d87b52b1db2085c9347c243f27fda5132d6693fa2bde9e6c8617` |
| NativeTest200.img | `5ae2df68b39bca79d35a94843dadf9d0fc1df65ea8ed45f79dccb1d0a2f82f48` |
| Module archive | `de612d3ae6c8e2ac37bb2e73162e6d9ea6a460ada03dc66aa26a0ceaabda8b8b` |
| Update plan | `1c7afec0db91b63017af1ac5b53b3ab212a13f850a4b41114e6dd0bbbad8f7cb` |

### Install and rollback boundaries

The offline [#198 to #200 rehearsal](opd2515-offline-update.zh-CN.md)
checked 1,790 files. The partial directory fixture included the previous
pair and desktop files, real loader inputs and dummy owner data and radio
files. A customized session was rejected. Only the previous menu and
session were replaced. Rollback restored all 69 original paths with
matching bytes, modes, owners and groups. Historical updates for #197,
#198 and #199 reproduced their original plans.

On the authorized tablet the ColorOS preflight initially failed because
`test -x` sees the noexec mount. The inspector now checks the mode bits
of the regular file without executing it. The device passed before
installation. The update wrote 87,777,855 bytes on sda16 and 105,372,748
bytes on sda17 before allocation rounding. It added the new pair, maint16
modules and the loader fragment, replaced the stock Gamescope session
and switched the existing menu last. After unmount and remount all
1,790 files verified. Only then were the two old NativeTest198 boot
files removed at the owner's request. A second readback passed and all
28 untouched ESP files including 16 macOS files matched. The volumes
were unmounted. Normal Boot remains the ColorOS recovery route. Restoring
#198 now requires its files again. The lab console provides administrator
access to a connected computer. No release was published.

### First boot of 200

After restarting from ColorOS, the serial console identified #200 and
maint16. The owner reported a normal picture. No session restart or
manual refresh switch was needed. KWin reported OpenGL ES, freedreno,
Adreno 829 and 144 Hz. The packaged `/usr/bin/kwin_wayland` retained
`cap_sys_nice` and ran with `AT_SECURE=1`. Its live map contained the
verified `mesa-cache` file. The KWin and DSI threads used RR priority 1.
No matching Gallium rejection or scheduling failure was logged in the
sample. Xwayland accepted `xdpyinfo` on the session display at 2520 by
1680. Plasma saw the same FolderView hash as in the #198 gesture test.

SDDM, GuestOS, SteamOS Manager, TuneD and armada-powerd were active.
Both CPU governors were conservative at 3,321,600 and 3,436,800 kHz.
GPU simple_ondemand covered 195–1,225 MHz. Six UFS disks used BFQ.
Clash 2.6.0-1 remained on ext4 and passed package verification. The
Gamescope session hash matched the updated file. The Wi-Fi interface
was up, Bluetooth was powered and the speaker card was present.

No suspend was recorded. A successful warm boot leaves cold start,
screen power cycling, suspend, physical input and playback open.
The experiment combines changes, so a clean first frame cannot assign
the visible fault to a single driver. Game execution and hub hotplug
remain deferred.

### Matched Mesa controls

The local `NativeMesa198` and `NativeMesa199` pairs use system 395f12b
and their original maint14 and maint15 modules respectively. Use the
[desktop control procedure](#separate-cold-boot-pair) with the corresponding
version and entry name. Only armada-mesa and armada-wake changed among
130 cpio entries for each original. Neither control was installed.

| Control | Config and cpio SHA-256 | EFI and image SHA-256 |
| --- | --- | --- |
| NativeMesa198 | `365d36830176b026ac6c828ab8c475ff75a84a3767111b85374e5d945deba1fc` and `53ae8a3b9edeb4c9b7e6b61bc6010cb993f96c1352b048562519a384f2e1e548` | `f76227dd9d75cfc6ae2325aaf14140969884ff41c02799608aea722fe189dd4f` and `b2882736abad404c08330270f87db2247fb0b0a03fde50f16dccc90635b6243e` |
| NativeMesa199 | `6c337cfb3ce9611ff64dc7805a464e1ad0963e46e8fec4fb4e37c0a4e865e9d7` and `1b3e544b86783e7847c54bc3b00644f3c70c97d97b178e6e8c0217eb9a3c256a` | `ef2f0d501abed7256eaa20a141c5e2f63c203d5e666f1a8c0b392ad90a648659` and `ad299bc4ce54351306812a4cc4b95a01fc3b72b904a87eeff95ae6c4fbdcd4ef` |

## Native 198 desktop control

### What ran on the tablet

After another boot of the original [NativeTest198](#native-test-198) the
owner again saw flicker and noise. KWin used llvmpipe at 144 Hz. The
packaged KWin binary had `cap_sys_nice` and ran with `AT_SECURE=1`.
Its library map showed the stock Gallium despite the session lookup path.
Plasma Shell already used the corrected library.

For this session only, a root-owned copy under `/run` kept the KWin
executable bytes and dropped the file capability. The stock wrapper
resolved it through a service-specific PATH. The service saw the corrected
Gallium without a private mount namespace. After one approved graphical
login restart, KWin reported freedreno and Adreno 829 at 144 Hz. The
owner confirmed the picture was clear. Xwayland accepted an X11 client
on the normal session display. The system library stayed unchanged.
KWin reported a failure to obtain real-time thread priority. Measure the
latency impact before considering wider use. The evidence does not isolate
the cause of the separate [screen power fault](#display-power-cycles-with-gpu-rendering).

The [selection change](#selection-after-a-three-finger-swipe) was also
loaded in RAM. The running FolderView override had SHA-256
`315f2c4e1c4095d0124e076f15e217833ab99276856b5590dcd7f7a3dad6cde3`.
The owner repeated the three-finger swipe, full release and one-finger
drag three times. The gesture worked and the selection cleared each time.

One requested menu sleep test produced two s2idle entry/exit pairs,
approximately 2 and 18 seconds long. The counters went from 0/0 to
2 successes and 0 failures. The short first cycle remains unexplained.
The same KWin and Plasma processes resumed with Adreno at 144 Hz.
Wi-Fi and USB device mode recovered. The owner reported normal picture,
mouse, selection and audio. A subsequent sample showed no connected
Bluetooth device and a muted sink. Continuous connectivity and
suspend during active playback remain open. Both CPU governors stayed
conservative at the Balanced ceilings of 3,321,600 and 3,436,800 kHz.
The GPU stayed on simple_ondemand with 195–1,225 MHz limits.

All six UFS logical disks reported BFQ. The installed Clash Verge
2.6.0-1.aarch64 executable was on the ext4 root and `rpm -V clash-verge`
reported no differences. The owner opened Clash and the preinstalled
Steam launcher and confirmed Store, Community and Library access. Both
applications had windows on the normal Xwayland display. GuestOS,
SteamOS Manager, TuneD and armada-powerd were active. The owner deferred
game execution and USB hub hotplug. The direct cable check covers only
device mode. No new RPM was installed in this test.

### Where the renderer changed

Inspection of the embedded initramfs in all four local images confirmed
the same compressed Gallium bytes. The #195 and #196 images used a bind
mount at the expected library pathname. #196 was never booted here.
Starting with #197, [change 486f696](https://github.com/Axiang-dev/oppo-pad-mini-linux/commit/486f69654fbcd7d6c072870a024229a1b588c73a)
moved the lookup to `LD_LIBRARY_PATH` to allow an RPM transaction to
replace the system file. The #197 and #198 images contain identical
`boot-armada` and `armada-mesa` scripts. The earlier loader fixture did
not exercise KWin with file capabilities. The [dynamic loader](https://man7.org/linux/man-pages/man8/ld.so.8.html)
ignores this variable in secure execution mode.

The retained #195 KWin journal had no `fd_pipe_new2` unsupported GPU
errors. Both #198 boots recorded six at login. On the latest boot the
errors preceded the session change and did not recur for the replacement
compositor. An older Vulkan probe warning also occurred on #195.
It cannot distinguish these desktop paths. There is no saved #195
process mapping proving which renderer it used.

Comparing [#195 to #198](https://github.com/Axiang-dev/oppo-pad-mini-linux-kernel/compare/c18a974843710d76f3065cb030ae0ce8fd62eb9d...0fe2c9d184b4591d3ecc999d9c3c2af45eaf91e8)
under the kernel GPU and display drivers leaves the Adreno GMU file
changed. The eight DPU and DSI files were already restored. The desktop
test kept the same running kernel and GPU firmware. This localizes the
renderer fallback to library selection. It leaves the exact mechanism
of the visible bands and any additional effect of kernel changes open.

### Separate cold boot pair

**Local build only.** The [system tree](https://github.com/Axiang-dev/oppo-pad-mini-linux/commit/8170b61b7549153e714e1975e2b2648ed250f8aa)
and [kernel tree](https://github.com/Axiang-dev/oppo-pad-mini-linux-kernel/commit/0fe2c9d184b4591d3ecc999d9c3c2af45eaf91e8)
produce a separate `NativeDesk198` entry. The kernel, DTB and maint14
modules use the #198 baseline. Of 130 initramfs entries only
[armada-mesa](../armada/early-boot/sources/bin/armada-mesa) and
[armada-wake](../armada/early-boot/sources/bin/armada-wake) differed by
content or mode from #198. The KWin workaround requires the diagnostic
marker, the tablet profile and exact hashes of the installed Mesa,
KWin, wrapper and unit. These inputs matched on the live device.
The ordinary installation image does not enable this diagnostic path.

Follow the [native procedure](#native-test-196) in an isolated build
directory. Use the #198 configuration, unchanged board DTB, runtime,
module tree and overrides. With the ARM64 cross toolchain and build
version 198, the changed steps were

```sh
python3 -B "$early/build-initramfs.py" --modules "$modules" --overrides "$overrides" \
  --runtime "$runtime" --efi-root-config --external-firmware \
  --external-speaker-calibration --diagnostic-console --output "$work/desktop.cpio"
scripts/config --file "$out/.config" --set-str INITRAMFS_SOURCE "$work/desktop.cpio"
make O="$out" olddefconfig
make O="$out" -j8 -o arch/arm64/boot/dts/qcom/molokai-oppo-ivy.dtb Image
python3 -B "$early/efi/build-boot-pair.py" "$out/arch/arm64/boot/Image" "$edk2" \
  "$work/result" --entry-name NativeDesk198 --radio-dtb-template "$template"
```

The board and config checks passed. Only the initramfs input path
changed in the configuration. The extracted kernel config and unpacked
embedded initramfs matched their inputs. The local manifest verified.
Hashes identify this build, including its local initramfs path.

| File | SHA-256 |
| --- | --- |
| Configuration | `f2e094b6eaeae8a62194d158d44865ac3a106e98e1a1b7dce655c7248b8a2c20` |
| desktop.cpio | `4a1a20d7de43f4e8b68abfd293e4c88217413edc25fc783e5ab10b16abbefd13` |
| NativeDesk198.efi | `4f1fb0e715c1483981c5737f46446a948d79290e0a85b368b420d47a992cbce9` |
| NativeDesk198.img | `d3a1afe1e4a2f81caa1092a9dce4f7164bf2ce2d5e86d034b68fd830d233f307` |
| NativeRadio.dtb, reused | `ff9bd9c76ed3e63fb4957e2641d4c5425027bc5da4113742f3c3e6bf3d61dc7f` |

The original pair and radio DTB on the tablet matched the local #198
hashes. All five external radio files were present. The mounted ESP had
115,920,896 bytes free at inspection. The new pair totals 87,777,792
bytes before filesystem rounding. Recheck before any approved addition.
Keep the original files, menu, radio inputs and macOS intact. The numeric
update tool targets NativeTest names. Do not use it for this second pair.

Both pairs have identical sizes and kernel release. Check hashes and
choose `EFI/Armada/NativeDesk198.efi` directly in BDS. Verify the KWin
user service drop-in, the process executable under `/run/opd2515-armada/kwin`,
its loaded Gallium, an X11 connection and the actual picture before
testing gestures. Fall back via `NativeTest198.efi` or ColorOS Normal Boot.
The original entry can still reproduce the startup fault. Neither a
cold boot of this pair nor a device boot of #199 has been observed.

## Native test 199

**Local build only.** The tablet was on [#198](#native-test-198) at the time of this test.
[Kernel #199](https://github.com/Axiang-dev/oppo-pad-mini-linux-kernel/commit/d9cdb3a1692c35d504dd579818e60ca52e1f6f5f)
restores the XN254 post-command waits at zero-based indices 31 and 227.
The stock panel definition at vendor revision
`ffca906674b2711c412b1c54cbfead5ec88e2081` contains four 2,793-byte
on-command streams. The fifth header byte encodes milliseconds.
All four request 30 ms after `9d aa` and 120 ms after `11` (exit sleep).
The 120 Hz table now matches all 238 command types, payloads and delays.
The other rates differ at the refresh selector, index 83. This change
leaves the existing refresh override and DSC parameters alone. The
additional 150 ms applies only to full panel preparation. There is no
device evidence yet that the waits prevent corruption.

The native build used the same system inputs as #198, exported from
`3e51a369fc90ff75ee092ab0bbacf85933c6573c`. Follow the
[native build steps](#native-test-196) with `KBUILD_BUILD_VERSION=199`,
`7.4.0-rc1-opd2515-maint15`, `NativeTest199` and `--candidate 199`.
The resolved config differs from #198 only in the release suffix and
local initramfs path. All four output hashes verified. Offline lookup
resolved 17 module requests to 41 objects. Applying all 1,788 files to
a private #198 fixture and rolling back restored the original bytes,
modes and owners. The device tree and six desktop files stayed unchanged.
No live update, cloud build or EFI Stub trial took place.

| Native #199 input or output | SHA-256 |
| --- | --- |
| Resolved kernel configuration | `0e6df53095e4f3ab6853e58aca02b2bbe5022ff23e5b3c7d14eda265c2b72575` |
| Built-in cpio | `d3c662fc79a5e41043cbe0a104a77cd987475bec2d6e73645502818cd5617d3f` |
| NativeTest199.efi | `117e519f363c29b7d0b11f51118fd01c25262ab70f9737a1eff25717c4df8177` |
| NativeTest199.img | `831b0f5e6ce5da9a78ddeb920e8298f98a092aa6d114d305d976344d3e5bc5ef` |
| Module archive | `d56efee401db45616073804d24f95c29dc401047105474e2f97d72706f2864ca` |
| Update plan | `e029006b643d3871c017ba849aa520a4010765f4903a4b26f80da68283881556` |

The kernel repository subsequently [built this source in Actions](https://github.com/Axiang-dev/oppo-pad-mini-linux-kernel/actions/runs/52328493024).
The native pair above remains a local artifact. A fresh [7.4 source comparison](opd2515-kernel-delta.zh-CN.md)
found five conflicts after replaying 317 patches, including the DSI PHY
file restored in #198. The smaller patch set still overlaps that file.
This comparison does not identify the cause of the display fault.

## Native test 198

### Boot and display comparison

On an OPD2515 with the existing ArmadaOS desktop, ColorOS ADB installed
the native #197 delta over #195. The original menu board was updated.
All 1,795 files passed readback after remount. The USB console reported
`7.4.0-rc1-opd2515-maint13`, build #197. The owner saw flicker, white
bands and noise at desktop entry, before system suspend. The boot logo
had looked normal. Switching from 144 to 120 Hz made the corruption
worse. A screen power cycle did not reliably clear it.

[Kernel #198](https://github.com/Axiang-dev/oppo-pad-mini-linux-kernel/commit/0fe2c9d184b4591d3ecc999d9c3c2af45eaf91e8)
restored exactly eight DPU and DSI files from #195, including the old
command-mode probes for this comparison. Adreno GMU, Bluetooth, audio,
the panel sequence, board and desktop inputs stayed at #197. The
[offline rehearsal](opd2515-offline-update.zh-CN.md) applied 1,788
files to a partial #197 directory fixture and rolled back to the original
contents, modes and owners. The separate tablet update installed the
maint14 modules on sda17, then the pair and menu entry on sda16. After
remount, all 1,788 files, the six unchanged desktop files and the 28
untouched EFI files including the 16 macOS files matched. Each old boot
pair was removed only after the replacement passed readback. Normal Boot
remains the ColorOS recovery path. Restoring an older test would require
its matching pair, menu and modules.

Serial confirmed native #198 with `7.4.0-rc1-opd2515-maint14`. The
owner reported the same fault after a 120 Hz startup. Restoring the
older display code alone did not resolve it. Neither test used the
separate EFI Stub. On both boots GuestOS, SteamOS Manager, TuneD and
armada-powerd were active. Balanced held both governors at conservative,
with limits of 3,321,600 and 3,436,800 kHz. GPU auto reported 195–1,225 MHz.
Bluetooth was powered, the internal sound card registered and the
installed Clash executable remained present. These are startup checks
only. Wi-Fi was disconnected at the time of the checks.

### KWin renderer

On the initial #198 session the KWin process had `CAP_SYS_NICE` and `AT_SECURE=1`.
Its maps and file hash showed the installed libgallium despite the Mesa
directory in the session environment. Plasma Shell loaded the corrected
copy. KWin reported llvmpipe. In two Wayland EGL probes with the lookup
variable unset, the stock library rejected the GPU ID and used llvmpipe.
A private read-only mapping of the matching library returned Adreno 829.

A temporary user service override applied that mapping to KWin alone.
After a display manager restart on the same boot at 120 Hz, KWin reported
freedreno and Adreno 829. The owner confirmed a clean desktop and working
touch. The global library digest stayed unchanged. The scanout format was
AR30 in both samples. The modifier changed from linear to Qualcomm
compressed. The renderer fallback is confirmed. Session restart and the
change of buffer layout prevent isolating the exact cause of the lines.
The temporary KWin override also produced a failed X11 socket and no
DISPLAY. In the user unit's private namespace the root-owned X11
directory appeared as UID 65534. A separate stat probe reproduced
that change in apparent ownership. Keep the override out of boot
images. The [boot helper](../armada/early-boot/sources/bin/armada-mesa)
now checks the staged Mesa library before exposing its normal name.
This staging change postdates both local images. A permanent solution
still needs to demonstrate KWin acceleration, Xwayland, Steam and an
RPM update together.

### Display power cycles with GPU rendering

Two short power key events 1.80 s apart preceded colored noise at
144 Hz. In the recording a lighter rectangle changed with touch.
The live DRM framebuffer changed during the fault. After another pair
of key events 1.53 s apart the owner confirmed recovery. Both samples
had the same KWin process, Adreno 829, 1680 × 2520 at 144 Hz, AR30,
Qualcomm compressed buffers and matching DSI link clocks. DRM state
differed only in the framebuffer ID and backing address. No GPU hang
or display timeout appeared in the sampled log. Neither capture
recorded a system suspend attempt. A normal DRM state alone cannot
establish what the panel displayed.

The following series logged 19 short key events and 10 DSI link
configurations without another reported incident. Two older shutdown
logs also show DSI reconfiguration while the session was stopping.
The owner recalls intermittent corruption at shutdown or restart.
Those logs cannot confirm the displayed image or a shared cause.
Keep desktop startup, screen off/on, session exit and system suspend
as separate checks. Stop the visual test if flicker returns.

On the same boot Wi-Fi connected and the kernel registered a Bluetooth
HID mouse. The owner confirmed mouse input, selection release and sound.
A later sample showed no connected Bluetooth devices and a muted sink.
Long-term connection stability and audio after system resume remain open.

### Selection after a three-finger swipe

On the same #198 boot, the owner reproduced a desktop selection box that
survived a three-finger swipe followed by a one-finger drag. This was
possible without system suspend. The live Plasma 6.8.2 process had the
original diagnostic FolderView override. It hides the rectangle inside
the close handler. The touch device reported zero active slots and
BTN_TOUCH released after both gestures. Earlier KWin warnings about a
missing touch down did not recur in the captured replay.

A temporary trace in Plasma Shell observed the end of a single touch
with the selection still active. The listener reported neither release
nor cancellation before a hold event about 0.42 seconds later. KWin
kept its PID across the shell restart. No cursor positions were logged.
The new diagnostic-only candidate uses a passive touch handler, waits
for normal release processing and calls the existing cleanup only for
the same unfinished press. A later press supersedes queued cleanup.
Host tests run the generated JS against missing and duplicate releases,
a newer press, an active contact and a long press. ARM64 BusyBox and
host sed generated identical QML. The original #198 and #199 images lack
this source change. See the [subsequent session test](#native-198-desktop-control). The boundary where release was lost remains open.

### Reproduction and hashes

The comparison reused the #197 native build procedure and local ARM64
cache with GCC 13.3.0, build number 198 and maint14. Configuration changes
were limited to the release suffix and the local cpio path. The stock
system inputs came from system commit `3e51a36`. Build the verified
board and follow the [native build steps](#native-test-196) with the
matching kernel, `KBUILD_BUILD_VERSION=198`, `NativeTest198` and
`--candidate 198`. Keep the debug console private. Verify the kernel
control with the following command in the kernel repository.

```sh
git diff --exit-code c18a974843710d76f3065cb030ae0ce8fd62eb9d 0fe2c9d184b4591d3ecc999d9c3c2af45eaf91e8 -- drivers/gpu/drm/msm/disp drivers/gpu/drm/msm/dsi drivers/gpu/drm/panel
```

| Native #198 input or output | SHA-256 |
| --- | --- |
| Resolved kernel configuration | `83c2c1dfdd4276aa219a6a5ac7f22eae879de8b59829ab060fa0adeae1b685a9` |
| Built-in cpio | `3d3c332e8e4e2d964245eb81cbe335c2a1eda8ef25d85c15e0b946e86911849c` |
| NativeTest198.efi | `66c2d01166ca4abe144d53eda62ea8fe42e4fae9af409d21bf1f4352ed122731` |
| NativeTest198.img | `dcae9fff65659cabd026935434d76237fa41b3318ac0b443e46b8544f200cb8a` |
| Module archive | `2bd2b082148b7da5392ac0622de945f81e919cf3f5d00f111e48529d45261bce` |
| Update plan | `26b108d95e0facafce93cb2c00a683b025ac59977f7c9a612a88c8e09aa0670d` |

## Native test 197

The initial build was offline. For the later tablet result, see the
[desktop comparison](#native-test-198). The two
[development kernel](https://github.com/Axiang-dev/oppo-pad-mini-linux-kernel/commit/68c1c0f6ff8a3b43814e8050bb39ce0c769da784)
profiles used the same local ARM64 build cache, separate staging directories
and different module releases. The builds reused local objects. No clean
cloud build, full rootfs rebuild or release took place.

| Output | Native #197 | EFI Stub experiment |
| --- | --- | --- |
| Module release | 7.4.0-rc1-opd2515-maint13 | 7.4.0-rc1-opd2515-maint13-efilab |
| Boot | NativeTest197.efi with the matching Android v4 image and embedded board | Raw ARM64 PE, external board and early archive, pending entry only |
| Debugging | Administrator USB console for private tests | No diagnostic console, ramoops writes or EFI runtime services |
| Modules | 1,772 in-tree, nine overrides | 1,772 in-tree, nine overrides |

The native [pair](../scripts/stage-armada-efi-lab.py) and
[module archive](../scripts/stage-armada-update.py) passed checksum checks.
Both builds passed board and resolved configuration checks. The dependency
test found 41 objects for 17 requested modules in each tree. The five
radio files and per-unit speaker calibration remain external. Four
[AudioReach patches](https://github.com/Axiang-dev/oppo-pad-mini-linux-kernel/tree/68c1c0f6ff8a3b43814e8050bb39ce0c769da784/tools/opd2515/armada-qdsp6)
matched the pinned Armada sources. The card now participates in ASoC
power management during normal playback. Test audio both with a game
playing and after a quiet suspend. The DSP response and the physical
amplifier state cannot be inferred from a build.

The [upstream comparison](opd2515-kernel-delta.zh-CN.md) found four text
conflicts when simulating the complete 317-patch series against #197.
The actual build retains OPD2515 Bluetooth supply and UART wake behavior.
The 314-patch comparison is a diagnostic control only.

The [EFI handoff inspector](../scripts/inspect-armada-efi-stub.py) with
`--candidate 197` verified the native image, matching menu tree, embedded
board and early archive. Its exit 3 correctly blocks direct use of that
image. The separate [EFI Stub package](../scripts/stage-armada-efi-stub.py)
passed PE, configuration, module ABI and early archive checks. Its build
index SHA-256 was `2bc5fffa3d7591d06476ed84e431bc82172b7be0d7d5cede78d09467d42436d4`.
A temporary private staging run matched the five radio files to an existing
local package and checked the two concatenated archives. The pending files
were discarded. Actual EFI memory ranges, low DMA space, reserved regions,
initrd delivery and the live root identity still require separate review.
Do not activate that entry.

The [offline update rehearsal](opd2515-offline-update.zh-CN.md) checked
1,795 files and applied the native #197 delta to a partial #195 fixture
made from archived inputs. The fixture included placeholders for game
data and the other OS. It switched the menu last and rolled back without
the delta. File contents, modes and owners matched the original snapshot.
The old 1,793-file #196 delta still verified independently. Ten transaction
tests passed, including one-time write damage and a second failure during
recovery. A repeated failure leaves the originals for manual recovery.
This procedure does not simulate a power cut or verify an installed disk.

Host tests used the pinned system files and simulated hardware for CPU
selection, power profiles, wake behavior, touch, Bluetooth, speaker service
registration, Steam setup, Turnip fallback and Gamescope recovery. The
TuneD helper also ran under the ARM64 BusyBox in QEMU. The pinned Stable
26.2.6 build still cannot enumerate the Adreno 829. Recheck the installed
driver after any Mesa change. No game, profile, suspend or boot result
from #194 or #195 counts as a hardware test of #197.

## Development after the local 196 build

The desktop performance menu now reads both CPU governors and the GPU
governor and limits directly from sysfs. It distinguishes a manual clock
request from what the kernel actually permits. This reports a range,
not an instantaneous clock sample. The CPU policy can also be changed
by Steam, so the menu shows the actual values without forcing a reset.
Seven offline image and [menu checks](../tests/test-opd2515-performance.py)
passed. The fake sysfs cases included equal CPU limits with different
governors and a rejected GPU request. The pinned Armada daemon passed
three simulated profile and resume sequences. Hardware checks remain open.

The [Bluetooth helper](../armada/device-config/bluetooth-address-setup)
now checks the onboard UART controller's index and sysfs instance before
setting its public address and after reading it back. A disappearing
controller can reappear during the original 50-second window. Ten tests
passed, including index reuse, conflicting addresses and a rejected
write. The check cannot make enumeration and a kernel command atomic.
It does not turn the radio on or run a blanket reset on wake.

The pinned root enabled armada-session-default.service before SDDM.
Its default-gamemode action overwrote the earlier desktop seed. An
isolated run with the stock session helper reproduced the ordering
problem. A temporary service override now uses default-desktop on
the standard setup. Local service overrides are preserved. The
[session test](../tests/test-armada-sessions.sh) covers both cases.
The [touch service](../tests/test-touch-start.py) can reopen a failed HBP
reader after two seconds, at most three starts in ten minutes. The
three readiness and recovery cases passed with simulated devices.
These startup changes require a new initramfs. The old #196 pair is
retained as build evidence only. No new tablet test was performed.

### Mesa and the desktop session

The old compatibility mount made the exact libgallium RPM file a mount
point. An update replacing that file could fail. The [session helper](../armada/early-boot/sources/bin/armada-mesa)
now checks both library digests and provides the one matching SONAME to
Wayland and systemd user services under /run. Changes to the installed
library cause the next boot to skip this workaround. A custom SessionCommand
is preserved. A new Mesa build still needs a separate GPU check.

The [later device check](#where-the-renderer-changed) exposed a KWin
compatibility gap in this session lookup.

The pinned ARM64 BusyBox staged the corrected library under QEMU. The
pinned ARM64 loader resolved libEGL_mesa's libgallium dependency there.
Fixtures exercised a replaced RPM file, a mismatched patch, custom paths
and fresh sessions. Actual DNF upgrade, reboot and gameplay remain open.
The host console test also now waits for the next prompt after echo before
sending SIGHUP. Ten consecutive idle-console fixtures passed. This check
does not cover active commands or actual USB suspend.

### Isolated EFI Stub build

The [lab target](../armada/early-boot/README.md#offline-efi-stub-experiment)
uses [kernel 38f898f5b](https://github.com/Axiang-dev/oppo-pad-mini-linux-kernel/commit/38f898f5bab4117c7dee112d795f2aa0b26b21ec).
Both the native and separate lab Kconfig profiles resolved and passed the
Armada checks. Only the lab uses the external tree, a separate module
suffix, an external non-diagnostic initramfs and disabled ramoops writes.
It retains OPD2515 interconnect handling. The normal paired build still
uses the native loader and embedded early userspace.

Three staging fixtures passed. A synthetic PE carrying the resolved lab
config passed validation. The existing #196 native Image, early archive
and module tree were each rejected by the lab validator as intended. The
real split-tree menu inputs matched. That earlier check ended before the lab kernel build. See
[the #197 lab build](#native-test-197) for later results. Before a trial, check the EFI allocator against the fixed
ramoops range [0xaffdbf000, 0xafffff000), low DMA, CMA and ADSP memory.
The experiment does not reproduce the native loader's RAM reclamation.

### Development build pairing

A manual run of [the rootfs workflow](../.github/workflows/armada-rootfs.yml)
on `port/opd2515-armada-alignment` calls the boot workflow at the same
system commit. Only the disposable checkouts receive the
[development kernel pin](../armada/opd2515-candidate-kernel.json).
The kernel tree was checked locally. The kernel build checks the compiled
board and resolved config. The generic ramdisk must disable the diagnostic
console and exclude private firmware. The rootfs job uses the current
run's boot file list digest, checks the exact file set, verifies every
file and compares the kernel lock before using any add-on.
It cannot fall back to the Preview 2 artifact on failure.

The Windows Agent artifact carries the two generated locks. Use this
Agent with the extracted boot and rootfs artifacts of the same run.
The development lock requires local assets. It cannot download from a
release tag. Five fixture cases passed with synthetic contents including
a different kernel lock, changed template, missing or duplicate entries
and mismatched job digest. Workflow YAML and embedded bash parsed locally.
No workflow was dispatched. No build lock was promoted or release created.

### Standard EFI handoff review

The [offline inspector](../scripts/inspect-armada-efi-stub.py) verified
the Android v4 wrapper and the 87,759,360-byte AArch64 PE image inside
#196, SHA-256 `7d33e1191deaa810e46cb80b2009fe00477ecdb03699ee52ec6f580735502ad5`.
It checked the embedded board, kernel config and initramfs. The initial
ArmadaLab device tree overlapped 8 KiB of the GPU microcode reservation.
The menu staging path for #196 now requires the same non-overlapping tree
as the kernel. A second inspection of that menu found no overlap. Neither
menu was installed in this experiment.

Both trees have a zero-length RAM placeholder. The current native loader
adds the RAM map at runtime. The built-in-tree kernel path imports RAM and
reservations only, discarding the EFI Stub's /chosen UEFI fields. Exit 3
from the inspector therefore blocks reusing this binary for direct boot.
Four fixture tests exercised the wrapper, embedded data, memory layout
and five-file radio initrd. No private package was used for those tests.
The root binding test only checked formatting and partition correspondence.

```sh
python3 -B scripts/inspect-armada-efi-stub.py --native "$native" \
    --prepared "$menu" --board "$board"
```

## Native test 196

**Offline build and checks only.** The tablet still runs [#195](#native-test-195-desktop).
The logged component list on #195 showed the DSI host and GPU bound to the
display controller. That evidence allowed removal of the empty-match
workaround and bring-up interrupt probes. It does not establish the cause
of intermittent corruption on wake.

### Inputs and build

Local Ubuntu ARM64 cross-build with GCC 13.3.0, kernel
[9a920956f](https://github.com/Axiang-dev/oppo-pad-mini-linux-kernel/commit/9a920956fbf79ba7446e7b4c79a7ac6fa9ecb6f7)
and system [45e71f6](https://github.com/Axiang-dev/oppo-pad-mini-linux/commit/45e71f62d3f256788411f80bc6ab88f14006f016).
Kernel commit 088a1297a subsequently aligned the CI number and its guide.
Later system commits cover test fixtures, test tooling, hashes and documentation.
The locked public image and its kernel pin remain unchanged.

Used the [#194 build sequence](#nativetest194-installation) with
`ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- LOCALVERSION=`,
`KBUILD_BUILD_VERSION=196`, the kernel commit date, build user
`armada` and host `opd2515`. The first config was the resolved #195 config
with `CONFIG_LOCALVERSION="-opd2515-maint12"`, external firmware and
empty initramfs. Checked the compiled verified-board.dts, ran
`make O="$out" -j8 olddefconfig` and `make O="$out" -j8 -o "$dtb" Image modules`.
Installed stripped modules into a private staging tree. Staged external drivers
with `tools/opd2515/stage-external.sh` and applied the runtime speaker
calibration patch with zero fuzz. After building the external modules, the
packaging steps used the following options.

```sh
python3 -B "$early/build-initramfs.py" --modules "$tree/kernel" \
    --overrides "$overrides" --runtime "$runtime" --efi-root-config \
    --external-firmware --external-speaker-calibration --diagnostic-console \
    --output "$ramdisk"
scripts/config --file "$out/.config" --set-str INITRAMFS_SOURCE "$ramdisk"
make O="$out" -j8 olddefconfig
tools/opd2515/check-armada-config.sh "$out/.config"
make O="$out" -j8 -o "$dtb" Image
python3 -B "$early/efi/build-boot-pair.py" "$out/arch/arm64/boot/Image" \
    "$edk2" "$native" --entry-name NativeTest196 --radio-dtb-template "$template"
```

This is one candidate. The final link embeds the matching diagnostic
initramfs. It exposes an administrator USB console. Keep all artifacts private.
No full desktop image was assembled.

| Local file | Bytes | SHA-256 |
| --- | ---: | --- |
| NativeTest196.efi | 12800 | dbca39fff4b15080450fc216021b806177903c0c910e1a460e9d231273154736 |
| NativeTest196.img | 87764992 | fdc73ed9144276ddc4b7f2390f302e799f49902dc94cc5a7ccbbbc62d79906e4 |
| kernel-modules.tar.xz | 18136840 | 68854e923e5f92f8506c545f51cf37b01c1e8947d41f2829c8b8ed51e6bc6c2d |
| NativeRadio.dtb | 110124 | ff9bd9c76ed3e63fb4957e2641d4c5425027bc5da4113742f3c3e6bf3d61dc7f |

Embedded config SHA-256 `c70108a8882cc7dbda215d82addfd52862905f47b539b5c68fa83074da60ec8f`.
The only config differences from #195 were LOCALVERSION and INITRAMFS_SOURCE.
Initramfs SHA-256 `f8eb8c59be843bf33001bc520ca0a4aff052dd8805c59ab8f55b1f9f30e90c24`.
The raw board DTB occurs once in Image and matches #195. NativeRadio.dtb also matches.
The extracted config, initramfs and embedded boot, wake, governor and speaker scripts
matched their inputs.

### Checks and limits

- [DPU test](../tests/check-dpu-te.py) extracted the tear-check assignments
  and register writes from a trusted kernel checkout. Eight synthetic modes
  matched #195 on OPD2515 with external TE and the Qualcomm baseline on
  other machines. The DTB check rejected a disabled GPU, disabled DSI,
  wrong board and two broken graph links. Actual panel output remains untested.
- On the locked Armada root, the stock power daemon selected Eco, Balanced
  and Performance against simulated frequency tables, including resume and
  saved manual GPU state. ARM64 BusyBox under QEMU produced the same three
  TuneD views and wake drop-ins as the host tools. The stock quirk set
  simulated pm_async to zero on request. No hardware limit was changed.
- The simulated login sequence selected Plasma first, allowed a temporary
  game session and returned to Plasma after a simulated reboot. Changes to
  the runtime SDDM directory last one boot. A matching Plasma build gets
  immediate selection hiding and deferred cleanup only in diagnostic mode.
  A different QML digest skipped the override. A JS fixture checked call
  order only. Real compositor and Game Mode transitions remain untested.
- Seven speaker cases passed after the fake remoteproc was corrected to
  translate stop into offline. The service waits up to two seconds for
  delayed ALSA registration after resuming udev. No change to amp tuning
  or calibration. The Turnip fixture exercised all three Steam ID sources,
  explicit settings, driver fallback, malformed manifests and shader caches.
- Module ABI, USB aliases and 17 offline dependency lookups covering 41
  distinct objects passed. No test inserted a host module.

### Offline update from 195

Run these from the system repository with private local inputs. The menu
stage checks five required radio files and the existing EFI components.
The [update tool](../scripts/stage-armada-update.py) takes the verified menu
directory. Both commands require new output directories.

```sh
python3 -B scripts/stage-armada-efi-lab.py --manager "$manager" --rootfs "$root" \
    --board "$board" --native "$native" --radio "$radio" --output "$menu" --candidate 196
python3 -B scripts/stage-armada-update.py --native "$native" --prepared "$menu" \
    --candidate 196 --output "$update"
```

The original 1,790-file rehearsal used plan
`cb6fe08c6b448aca91de71044a3d3bdfd608b0666f96d4c65b3ad4cb6d871b4e`.
The revised offline plan checks the #195 desktop power menu and Bluetooth
helper before replacement. It includes the corrected device tree for
ArmadaLab and specifies mode 0755 for the Bluetooth helper. All 1,790
earlier files remained byte-identical. The 1,793-file plan digest is
`e6ab56c4be6b8759a5165027c31e283bcd08fcc55866810886635d234e675133`.
This exercise still uses the original #196 binary. Do not deploy it
as a test of changes to boot-armada made after that build.
The [inspection tool](../scripts/inspect-armada-update.py) checks the pinned
plan and every staged file offline. Add `--serial "$serial"` only for a
connected, rooted ColorOS tablet. It uses temporary mount points, mounts
both Armada partitions read-only, disables journal replay on ext4 and
requires confirmation of both unmounts. It checks the previous pair,
menu, Turnip files, module index, root identity, EFI components, radio
file sizes and absence of the new paths.

```sh
python3 -B scripts/inspect-armada-update.py "$update" --candidate 196
```

To wait for a specific USB tablet while it reboots into ColorOS, pass its
serial and a timeout in seconds. The optional wait checks only the selected
ADB transport and boot properties. It expires if the tablet stays offline
and aborts on an unexpected model. After Android reports boot completion,
the checker makes one read-only inspection. It has no install step and
does not automatically retry after a mount or inspection failure.

```sh
python3 -B scripts/inspect-armada-update.py "$update" --candidate 196 \
    --serial "$serial" --wait-usb 1800
```

The real offline payload passed this check. Device responses and error
paths were simulated. The Windows ADB client waited for an absent USB
device. A successful USB reconnect and inspection still require a tablet. The payload byte count is a lower bound. Allow
additional space for filesystem overhead and any transfer staging.
This check provides no permission to install. Repeat the preconditions
immediately before an authorized write.
Retain the local firmware, calibration, root config, other operating systems
and game data. Normal Boot in BDS remains the ColorOS recovery path.
For the remaining checks see the [tablet plan](opd2515-upstream-plan.zh-CN.md).

### Offline rehearsal of the 195 to 196 update

A local rehearsal used temporary directories, saved #195 boot and
Turnip files, dummy radio inputs and a synthetic disk identity. BusyBox
ran the file checks with block-device reads stubbed out. The original
probe accepted a config with the correct UUIDs in the wrong order. The
boot reader would reject it. The probe now embeds the [same parser as
the initramfs](../armada/early-boot/sources/bin/read-armada-root-config).
The [regression cases](../tests/check-armada-update.py) cover swapped
lines, uppercase UUIDs, a zero UUID, CRLF, a missing newline and extra data.

Three of four chunks failed the archive digest without changing the old
menu. Adding the missing chunk restored the archive. A single-byte
change in the staged IMG failed verification before switching the menu.
After restoring the IMG, all 1,790 files matched in the temporary tree.
The old pair and a stand-in for another OS remained intact. This exercise
did not test ADB transfer, actual partition mounts, a physical disconnect
during writes, or boot on the tablet.

## Native test 195 desktop

After the [incremental installation](#nativetest195-installation) the
USB console reported OPPO Pad Mini OPD2515, #195 and
`7.4.0-rc1-opd2515-maint11`. The owner confirmed a visible desktop and
working touch. The calibrated HBP input device appeared with zero touch
service restarts. Plasma, SDDM, GuestOS, SteamOS Manager and armada-powerd
were active. No failed system units were listed. The user bus reported
DeviceModel `("oppo_pad_mini", "OPD2515")`. The internal speaker sink
appeared and Bluetooth was powered. Playback and pairing are separate tests.

At login armada-power reported Balanced with automatic GPU control, but
both CPU policies used schedutil. Powerd became active at 8.21 s and
TuneD at 8.46 s. TuneD logged setting schedutil on all eight cores.
Its balanced profile selects that governor. The GPU minimum was briefly
390 MHz and returned to 195 MHz before manual switching. The source of
that transient remains unknown.

As the desktop user, `armada-power profile Eco` and then
`armada-power profile Balanced` changed SteamOS Manager's performance
property and both CPU governors to the requested settings. Eco capped
policy0 and policy6 at 2016000 and 2227200 kHz and GPU at 975 MHz.
Balanced restored 3321600 and 3436800 kHz with GPU at 195–1225 MHz.
A later sample still showed conservative on both groups. The localized
menu's status reader worked under the desktop account. No service was
disabled. Resolve TuneD ownership before relying on profile persistence.
The graphical selector, Performance, game load and suspend on this build
remain to be tested.

## NativeTest195 installation

After the owner confirmed the replacement, the ColorOS update used the
[local #195 candidate](#native-test-195) and the menu pin in 3e05d57.
The resolved config SHA-256 was
`d5b459d48177a21f94b21afb2c9a56d0b8979a9066563cf980d16e9546e49349`.
The diagnostic initramfs SHA-256 was
`1733e022c9f4327f1012331a315727e303c1a3ca8baf699d51425c98abff3454`.

An ADB interruption left a partial temporary transfer before any partition
write. Six individually verified chunks reconstructed the complete archive.
The transfer SHA-256 was
`a40de855fcefa28790f6b053482a7c45619a1b83553f056d9b2c531a6ed41a5a`.
The temporary upload was removed after verification.

- Added the maint11 module directory, SteamOS Manager mapping and two
  desktop menu files on armada-root (sda17). All 1,785 module tree files
  and three additions matched after unmount and read-only remount.
  The previous modules remain in place.
- Added the #195 pair on armada-esp (sda16), checked both files after a
  remount, switched the ArmadaLab entry, verified it again and removed
  only the #194 EFI and IMG files. Final readback confirmed the new pair
  and menu. All 16 macOS files, five radio files, root config, radio DTB
  and ArmadaLab executable matched their pre-write hashes. Free space was
  113,204 KiB. No partition resizing or root image replacement occurred.
- The installation result covers stored files only. In case of boot
  failure select Normal Boot in BDS for ColorOS. Restoring #194 would
  require its matching EFI pair and menu entry.

## Native test 195

This diagnostic candidate bundles the performance menu, SteamOS Manager
device mapping and touch startup change. Local ARM64 cross-build from
[kernel c18a97484](https://github.com/Axiang-dev/oppo-pad-mini-linux-kernel/commit/c18a974843710d76f3065cb030ae0ce8fd62eb9d)
and system 54887d4 using the [#194 procedure](#nativetest194-installation),
build number 195, maint11 and `--entry-name NativeTest195`. The
administrator USB console is for local testing only. Do not distribute
the diagnostic image. Keep the public lock unchanged.

| File | Bytes | SHA-256 |
| --- | ---: | --- |
| NativeTest195.efi | 12800 | 18b22d5a0dc15b2e4f788b24a471bfd14ff175e18f2f2f95f71b1d9cd9438837 |
| NativeTest195.img | 87764992 | c84cae3bdc3bcba6645e28896beef32d82939834b021977d32d95b88532f43a3 |
| kernel-modules.tar.xz | 18136940 | f39dc4faabe51617d43df6283a391e8e2e095ff030be407201a911245132dae6 |

The built-in DTB occurred once in the kernel. It and NativeRadio.dtb
matched #194 byte for byte. Only LOCALVERSION and INITRAMFS_SOURCE
changed in the embedded config. The new check rejected copies missing the
conservative governor, userspace GPU governor or Qualcomm temperature
sensor support. Module ABI, aliases and 17 dependency lookups passed
with 41 distinct objects. The embedded boot script matched the source
after expansion of the two empty disk identity fields for EFI handoff.

On #194 the installed profile resolved both CPU groups. Powerd reported
Balanced and automatic GPU control. SteamOS Manager exposed the three
profiles but still reported an unknown model. The device tree contains
`oppo,opd2515`. The [additional table](../armada/device-config/sm8845.toml)
matches that identifier and leaves policy with the Armada remote. The
four [pinned policy inputs](../armada/stage-opd2515-performance.py)
matched the installed files in a read-only check. The tablet desktop
user belongs to the wheel group permitted by the stock power service.

[Offline policy test](../tests/check-armada-power.py) with the locked
Armada root and #194 frequency tables exercised the shipped daemon against
temporary files. The [stock profile file](https://github.com/armada-os/armada/blob/dfed5d61e344c473c6e3c654f4090d7f618f3a5a/system_files/usr/share/armada/power-profiles.conf)
has no dedicated SM8845 underclock table. The generic ratios selected
these requests after simulated suspend and resume.

| Profile | CPUs 0–5 cap in MHz | CPUs 6–7 cap in MHz | Automatic GPU range in MHz |
| --- | ---: | ---: | ---: |
| Eco | 2016 | 2227.2 | 195–975 |
| Balanced | 3321.6 | 3436.8 | 195–1225 |
| Performance | 3321.6 | 3436.8 | 1225–1225 |

A simulated manual 590 MHz request resolved to 589 MHz. These numbers
are requests. Measure limits and actual clocks separately on hardware.
The desktop menu calls the original CLI. The existing tuned slider uses
a separate interface. No voltage, cooling, charging or per-game Turnip
settings changed.

The touch gate rejected absent input, a disabled panel and an external
display, then accepted an enabled internal DSI display on card2 without
KWin. SDDM starts independently and still selects Plasma. Check first
login, touch, Steam model, governor readback, sleep and game load on
hardware. Gamescope session transitions remain open.

## NativeTest194 installation

[Kernel 5ea4e6710](https://github.com/Axiang-dev/oppo-pad-mini-linux-kernel/commit/5ea4e671085ee4073ab5c55cc08cd35ed340b3fb)
and system c0aa558, local Ubuntu x86_64 cross-build, ARM64 GCC 13.3.0.
This is a private diagnostic build. Its USB console provides administrator
access. Keep it off public images. The published system lock remains at #188.

- The #193 log reported an 8 KiB overlap. The new built-in board DTB
  gives the GPU the last 8 KiB of the same reserved range. No pages are
  returned to Linux. Only one byte changed. The final Image contains the
  new board blob once and no old blob. The EFI RAM handoff is unchanged.
- The controller lacks a verified MCQ window. Set
  `ufshcd_core.use_mcq_mode=0` to start with the working single-doorbell
  path. This does not enable MCQ or change UFS gear. Five of six #193
  scheduler writes returned busy. Serialize BFQ selection on this UFS
  host, retaining the distribution rule for other disks. Six concurrent
  fixture events passed. Fedora udevadm verified the generated rule.
- OPPO's [charger header](https://github.com/oppo-source/android_kernel_modules_and_devicetree_oppo_sm8845/blob/oppo/sm8845_b_16.0_pad_mini/vendor/oplus/kernel/charger/v2/charger_ic/oplus_hal_adsp.h)
  identifies 0x58 as BC_APSD_DONE. Refresh USB properties only. UCSI
  still owns OTG. A new CID notification may shorten an existing delay
  of up to 20 seconds. Host C checks covered deadline wrap, an earlier
  pending deadline, the retry budget and blocked states. Temperature,
  role, firmware acknowledgement and current requirements remain.
- The three installed Armada USB autosuspend, InputPlumber and uinput
  rules matched dfed5d6. Retire the two redundant controller preload
  units. Keep generic USB HID, Armada's four HID preloads and kernel
  modalias loading for xpad. Five sample mappings resolved offline.
  See the [hardware results](#native-test-194-usb-hotplug) below.
- [Turnip](gpu.md) uses the upstream game settings resolver. The locked
  defaults on #193 contained no per-game entries. A manual winnative
  selection survived Steam pressure-vessel on #193 and vulkaninfo saw
  Adreno 829. Verify the new helper and game rendering separately.

Build with the resolved opd2515_defconfig, external firmware and empty
initramfs first, KBUILD_BUILD_VERSION=194, LOCALVERSION empty. Run
`tools/opd2515/check-board.sh` on the compiled verified-board.dts,
`tools/opd2515/check-armada-config.sh` on the resolved config, then
`make -j8 -o arch/arm64/boot/dts/qcom/molokai-oppo-ivy.dtb Image modules`.
Use the [#193 procedure](#local-193-test-package) with maint10, a rebuilt
built-in FDT object, diagnostic initramfs and `--entry-name NativeTest194`.
`tests/check-armada-desktop-modules.sh` resolved 17 modules and 41 objects.
`armada/check-opd2515-modules.sh` passed on the unpacked archive.

| Input or output | SHA-256 |
| --- | --- |
| Initial config | d2fe3ef5ba3d3710df4b86506c0c6fd36169ff6d947e598675ddba2c6c0a2aec |
| Embedded config | 6203c7be9ff20296e269ca8f621464b0fdd47aee61a07e97b912edc75b4a2fba |
| Board DTB | 17fedd934cb707455b10cde98d718e00f1e2baea5a9d6cc9903f58d93f3ccf6a |
| Diagnostic initramfs | d49404238361637bf7bdf423cfea18802c31783b72f9737af4459cc6fb1f1cfd |
| NativeTest194.efi | 2bf3d6a273e4dc2796b2db74aa5d512852aae140a23b67454e570fa2c3cfafec |
| NativeTest194.img | 939254971be917793886922965b41c802eb3c515aa8e3541d4914c3dbfbf624b |
| kernel-modules.tar.xz | caea8396524f02ba406b84133dda301085458c3017dc7cf0639717c37ea52a3a |
| Menu entry | c7683e39a273510294f7fabb7ecbc1d0cb476707cf2daf5ba26bb8b28db7d89d |

ColorOS installation targeted the existing sda16 and sda17. The owner
requested a single Armada kernel on EFI. After verifying #194, we updated
the menu entry, remounted and verified it before removing the #193 pair.
Final readback passed for both boot files, 1,785 module/index files,
five system files and the service links. All 28 other EFI files matched,
including 16 UniXNU files. No macOS boot was attempted. Older rootfs
module directories remain. Normal Boot in BDS is the recovery route.

## Native test 194

Direct BDS selection reached #194 maint10 over the diagnostic console.
Systemd reported running. GuestOS, SteamOS Manager and InputPlumber
were active. The 8 GiB swap file was active, the speaker card registered,
Bluetooth was powered, Wi-Fi connected and USB configured. All six UFS
logical disks selected BFQ. No overlap or failed MCQ transition appeared.
The two old controller units were absent. The four upstream HID modules
were present and a sample USB alias resolved to xpad without preloading.

The installed helper generated the default Devel policy. In the real
SteamLinuxRuntime_4-arm64, a synthetic Steam ID and simulated Proton
environment reported Adreno 829 through vulkaninfo for Devel and WinNative.
Unmodified discovery saw llvmpipe. Both system and packaged Stable 26.2.6
rejected the chip. The follow-up helper e6bcfd1 limits fallback to the
observed system library digest, preserves explicit Vulkan overrides and
passed the installed Armada resolver with synthetic per-game preferences.
The updated host service completed on #194. No game FPS test here.

Remaining observations include a PMIC GLINK to ADC link warning, a later
Type-C port link to that ADC, one Bluetooth reassembly error, QPC0 and
QUP4 interconnect lookup messages, ADSP diagnostics and a KDE I2C access
warning. Check hardware behavior separately before changing power policy.
See the [later s2idle test](#native-test-194-suspend). Menu boot remains untested on #194.

## Native test 194 USB hotplug

The owner reported recognition of one controller in Nintendo, Sony and
Microsoft modes and that reconnecting the hub after a pause worked.
The kernel recorded two hub connections (initial attachment and one
reattachment). The host received firmware confirmation of OTG power on
and off twice. On the second attachment the CID read returned 1, the
driver requested redetection and the firmware acknowledged power on
about 340 ms later. This interval starts at detection, not physical
insertion. No manual power or driver commands were used.

Keyboard and mouse input devices appeared on both attachments. Kernel
and udev events showed the following on the controller port.

| Controller mode | Driver | Evidence |
| --- | --- | --- |
| Nintendo | hid_nintendo | Pro Controller input and IMU, joystick event |
| Sony | hid_playstation | DualShock 4 registration, touchpad, motion and joystick events |
| Microsoft | xpad | Generic X-Box pad and joystick event, module registered on demand |

Port 3 logged five failed USB configuration reads (error -32) and one
port power cycle attempt. Subsequent enumeration succeeded. The cause
remains open. Do not infer button mapping, rumble, gameplay or continuous
operation from these input registrations. With the PC cable reattached,
OTG output was off, the USB device state was configured and the console
responded. Systemd was running without failed units. The temporary input
event monitor was stopped. Cold boot and suspend with a hub remain to test.

## Native test 194 suspend

One desktop sleep and wake completed on #194. The owner confirmed the
display, Bluetooth mouse, touch and audio. The system used s2idle. The
kernel success count increased from zero to one with zero failures.
Wi-Fi shell access resumed, one Bluetooth device was connected, the
speaker card was present and the diagnostic serial shell responded.
The USB device state was configured before and after the cycle. The
kernel logged a USB HS-PHY L2 warning during suspend and restored UCSI
notifications on resume. An earlier Bluetooth reassembly error predates
suspend. This check does not cover deep sleep, an unplugged cycle,
overnight drain or a hub attached during suspend.

## Runtime directory handoff

On #194 the desktop inherited a root-owned tmpfs with mode 1777 at
`/run`. OpenSSH rejected a diagnostic authorized keys path there because
of the parent directory permissions. Commit 12d817a sets mode 0755,
nosuid and nodev before staging. The init process checks mount success
and the CI boot build checks the packaged script. No SSH service is
added to the image.

Rebuilt both ramdisks with the #194 modules, overrides and runtime using
`build-initramfs.py --efi-root-config --external-firmware --external-speaker-calibration`
with and without `--diagnostic-console`. The packaged AArch64 BusyBox
passed shell syntax checks under QEMU. In a private WSL mount namespace,
the same BusyBox mounted a temporary directory with those flags. After
a mount move, the directory was root-owned, readable and traversable by
an unprivileged account. Only root could create a file there. The
diagnostic console fixture passed. This change awaits a future boot.
The running #194 ramdisk is unchanged.

| Offline ramdisk | SHA-256 |
| --- | --- |
| Console disabled | b8b8faeeac9ef2d2dce42e6af04f36246bcc14084b4828ea81f08801b9b328af |
| Local diagnostic | 8f238f2892127fd1e5676df60a8ce727184e4d21a86a84117d5b926bb89a0333 |

## Native test 194 Alien Swarm

After the s2idle cycle the owner launched Alien Swarm through desktop
Steam and reported normal play in the mission. Steam spent around 46 s
checking the shader depot manifest before proceeding to installation
scripts and cloud sync. This was a single launch.

The installed policy had Devel as its default and no dedicated driver
entry for game 630. During play the game process used the generated
Adreno manifest, TU_DEBUG=sysmem and 1280 by 720 launch arguments.
Its memory map included the host Armada Turnip Devel library and
`syswow64/d3d9.dll`. The mapped DLL matched Proton 11 ARM64's i386
DXVK copy byte for byte by SHA-256. In two separate four-second samples,
the same MSM DRM client of `swarm.exe` accumulated 1.33 s and 1.59 s
of GPU time. Count each DRM client once even when multiple file
descriptors refer to it. The desktop compositor was excluded.

This verifies actual GPU execution under the default driver policy.
There was no new DXVK log naming the GPU for this launch. The device
identification comes from the separate Vulkan probe above. This test
does not measure FPS or validate other games or a Steam driver switch.

## Native test 194 profile rehearsal

The kernel device tree identified the OPPO Pad Mini. The existing
rootfs still returned unknown because the incremental #194 installation
did not include the branch's offline profile stage. The active CPU
policies covered cores 0 to 5 and 6 to 7. The unmodified launcher
resolved the prime preset to all eight cores.

On the tablet, a temporary root with copies of the installed inputs
and three desktop completion files was staged twice with a519bc6.
The real device-env read the device tree without a model override.
Armada reported oppo-pad-mini and SM8845. Its installed armada_perf
resolved prime to 6 and 7, big and all to 0 through 7. No live CPU
affinity, regulator, power or frequency setting changed.

With the new profile and old signatures, desktop-bootstrap-lib reported
all three steps incomplete. With the migrated copies it reported all
complete. The migration updates only the device field of exactly known
markers and preserves owner and mode. No KScreen layout is edited.
Eight tests passed under both root and an ordinary account using
`python3 -B tests/test-device-profile.py`. Also verified on the running
desktop that /usr/bin used the persistent ext4 root, the installed Clash
RPM and executable were present and the speaker service was running.

## Native test 194 installed profile

After the game test, the owner approved a five-file update to the existing
Armada root on sda17. The running kernel was #194 maint10. The stock
device-env, defaults and desktop-bootstrap-lib matched the inputs of the
[profile rehearsal](#native-test-194-profile-rehearsal). The profile was
absent and all three markers still used the old unknown ID.

The serial maintenance session installed the profile, migrated the device
field in the three existing desktop markers and switched device-env last.
The changes matched a519bc6. All five contents, owners and modes were
verified. An independent unprivileged Wi-Fi session confirmed the same
file hashes. No EFI update, KScreen layout edit or service restart occurred.

| Installed path under /usr | Bytes | SHA-256 |
| --- | ---: | --- |
| lib/armada/devices/oppo-pad-mini.conf | 346 | 406f4a037fa41e5594882ef7bfc21b758c9e861b1ad8fb83bcf596c0ccfd3de7 |
| libexec/armada/device-env | 5166 | 2ed38cb86ef43faa461b1768ce1c0dd1c69c24f7ecdb479f5b442bb285deeeda |

With model and device directory overrides unset, armada_perf.device_env()
reported oppo-pad-mini and SM8845. resolve_cores returned 6 and 7 for
prime and 0 through 7 for big and all. The installed desktop bootstrap
helper reported rotation, scale and dual-screen setup complete. Both CPU
governors remained conservative, sleep remained s2idle and the profile
set no IRQ or GPU clock limit. Powerd, GuestOS and SteamOS Manager were
active. A new login and power management under load remain separate tests.

## NativeTest193 installation

The tablet owner requested one Armada version alongside macOS. This
supersedes earlier instructions to select #188 for rollback. The tablet
now has a single native Armada pair. BDS Normal Boot still leads to
ColorOS for recovery. Neither older pair is selectable on this ESP.

From a running #191 desktop, the OPD2515 serial console verified sda16
(armada-esp, mounted at /boot) and sda17 (armada-root, mounted at /).
The [local #193 package](#local-193-test-package) was verified in tmpfs.
All 1,785 module and index files matched after installation in maint9.
The staged swap service and controller preload file matched their
[expected digests](#combined-desktop-candidate-193). No existing kernel
module directory was deleted. No partition changes or rootfs replacement.

The ESP had 47,869,952 bytes free. Remove the verified #191 pair first
while #188 remains available. Install #193, sync and verify both files
with direct reads. Switch the single menu entry to #193. Its SHA-256 is
`fee9cc66adb2502c48fdc969d513522ef72b5adaa6cf1565b19dccaf479a5550`.
Only then remove the #188 pair and repeat readback. The 16 UniXNU files
matched their prior content, as did the manager, radio DTB, five firmware
files and root configuration. Free space increased to 115,920,896 bytes.

For offline menu reproduction use the [lab script](../scripts/stage-armada-efi-lab.py)
with `--candidate 193` and the exact verified local pair. The historical
default is 188. `python3 -B tests/check-armada-efi-lab.py` checks the new
menu digest, wrong image refusal and staging without the older files.
Installation and readback alone do not verify boot or the new service order.

## Native test 193

COM20 reported `#193` and `7.4.0-rc1-opd2515-maint9`. The tablet reached
an active Wayland session with Plasma, WirePlumber and PipeWire. The
owner confirmed touch, Bluetooth mouse operation and audible speaker
playback. The mouse result is a user test. A separate sample showed zero
connected Bluetooth devices, so continuous connectivity remains unverified.

- The active boot target was opd2515-armada-probe.target. Systemd reported
  running with zero failed units. Boot took 3.206 seconds in the kernel
  and 9.954 seconds in userspace. This excludes BDS and menu time.
- The 8 GiB disk swap file was active, /tmp was tmpfs and the journal
  contained no ordering cycle or missing module reports. The two new
  system files matched their staging hashes after reboot.
- RFCOMM, snd_seq and iio_trig_hrtimer loaded. Bluetooth was powered and
  Wi-Fi associated. GuestOS mounted both SquashFS images and the overlay.
  SteamOS Manager and armada-powerd were active. /dev/ntsync was present.
- Both #193 boot files, the single menu entry and the 16 macOS files
  still matched after reboot. No macOS boot was tested. No independent
  test of menu handoff, game performance, hub reconnection or suspend yet.
  RNDIS host, EROFS and CIFS passed module dry runs only.

### Diagnostic console stop

During shutdown from #191 the only running stop job at one sample was
opd2515-armada-console.service. Its interactive shell remained in the
stop-sigterm state with a 45-second timeout. On Ubuntu and on the tablet
running #193, isolated Bash pseudo-terminals invoked as interactive sh
survived SIGTERM and exited on SIGHUP. The tablet check used separate
child processes without stopping COM20. Commit 0c77c5d changes the
diagnostic unit's stop signal for the next initramfs. The public path
still masks the console. Run `bash tests/test-diagnostic-console.sh`.
This change is absent from the installed #193 package. Verify a real
shutdown and post-suspend console restart on the next build.

## WCN7750 driver candidate

[Kernel #189 source](https://github.com/Axiang-dev/oppo-pad-mini-linux-kernel/commit/fe2945bfb7852435c71bcfe7ee9de3b93f9bbba5)
uses a separate maint5 module directory. Keep #188 (maint4) as a complete
fallback. Neither the system lock nor the tablet was updated for this test.

- Bluetooth adapts [Armada patch 1166](https://github.com/armada-os/armada/blob/dfed5d61e344c473c6e3c654f4090d7f618f3a5a/packages/kernel/patches/1166-Bluetooth-qca-add-WCN7750-support.patch)
  to the QCA UART driver. OPD2515 uses six supplies, board-specific NVM,
  calibration and the existing power-down sequence. Leave the eight-supply
  profile and HFP offload off this tablet.
- Wi-Fi uses [the Linux 7.4 series](https://github.com/armada-os/armada/blob/5fe5bafb3743eef51ed72998622ef484412b497c/packages/kernel/patches/series)
  because the older series conflicted with this tree. The selected patches
  (0039–0041, 1140–1160 and 1183) are unchanged. Apply the tablet patch
  last for five supplies, PAS calibration, PHY microcode, allocation size
  and optional trace configuration. Patch 1183 limits 6 GHz to HE.
  The rootfs revision and ColorOS collection steps stay unchanged.

The Git index snapshot reproduced all 25 source patches byte for byte.
Staging with zero fuzz reproduced the reviewed Wi-Fi sources. The board
DTB passed the [supply check](#wcn7750-board-supplies). ARM64 object builds
passed for btqca, hci_uart, ath12k and ath12k_wifi7 including AHB.
The [#189 kernel build](https://github.com/Axiang-dev/oppo-pad-mini-linux-kernel/actions/runs/52055268123)
passed. GitHub reports artifact 17955402080 with archive SHA-256
`10631a1460dcbe36a87f07619f7196de3458f32e87817466cf1d5fc8131b9b3e`.

Before switching the lock, boot the matching kernel and modules separately.
Check unplugged cold boot, Wi-Fi reconnection, Bluetooth address match,
mouse and controller input during traffic. Toggle each radio while the other
is active, then repeat after suspend. Keep device addresses out of logs.
If either radio fails, return to the matching #188 boot entry and modules.

## Armada kernel configuration audit

The [comparison](opd2515-kernel-config.zh-CN.md) uses Armada 20261109.dfed5d6,
the live #188 config read over serial and the resolved
[#190 kernel source](https://github.com/Axiang-dev/oppo-pad-mini-linux-kernel/commit/e831a2f2ae393be779f021426f22bfeda3b25e7b)
configuration. Local host ran Linux x86_64 with GCC 13.3.0 targeting ARM64.
The original configs and device files stay local.

| Input or report | SHA-256 |
| --- | --- |
| Linux 7.2.6 extracted config | `709b33848cd7a9e09c9cfac05a7a8adaaae0a980450880fbd100459df8906551` |
| Running #188 uncompressed | `ed873a58d36991705306ec3110e7a715f9666def02e1596849ae7bb588757500` |
| Local #190 CI settings | `ee01e5e60a947c4ef3645cea89ed17ae19e17a67702525878bfed719c3c94b16` |
| #188 difference table | `49d6fdfa0d4f92ab0ddcb4ba8712d8c7e60a5abc9f6099c03f0f99b109a1907e` |
| #190 difference table | `db595d2c25fa7f2ff7a7980ff981fd533cc2fc6216331c85476830beadf7f7a1` |

On #188 the mount failed with unsupported Zstd compression. Local
`unsquashfs -s` confirmed Zstd on both GuestOS images. On #190
`make O="$out" ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- fs/squashfs/`
included zstd_wrapper.o in built-in.a. Affected FEX, input, NT sync and
firmware objects compiled. All 26 required options passed after olddefconfig.
The check rejected #188 and a copy with just SQUASHFS_ZSTD disabled.
The locked boot builder runs the source check when provided. The existing
#188 lock remains unchanged. [Full compile job](https://github.com/Axiang-dev/oppo-pad-mini-linux-kernel/actions/runs/52057827329).
The separate steamos-manager error was investigated below.

## Native test 191

The [kernel CI job](https://github.com/Axiang-dev/oppo-pad-mini-linux-kernel/actions/runs/52059499326)
passed in 60 minutes 28 seconds with 1,758 in-tree modules. Artifact
17958615882 had SHA-256 `d7daa0174dfe299c137bc9c60aed4f0ef31a799d17597e4e50f2834efe918011`.
The image's embedded config matched the archived config. The CI image had
a trailing plus in its kernel release and omitted both the module archive
and the device initramfs. The tablet uses a local build of the same
[kernel revision](https://github.com/Axiang-dev/oppo-pad-mini-linux-kernel/commit/eb9ed880841de3d5cb6b3a071ecc426b6b6197e1)
and [boot builder](https://github.com/Axiang-dev/oppo-pad-mini-linux/commit/8001ba442836b0cf0365a798678ea1cb8bac5682).
The system build lock stayed at #188.

On Ubuntu x86_64 with GCC 13.3.0 targeting ARM64, set
`KBUILD_BUILD_VERSION=191 LOCALVERSION=` in the build environment. Use the
verified board DTB, clear external firmware and initramfs config paths for
the first pass and run `make O="$out" -j8 -o "$dtb" Image modules`.
Install with `INSTALL_MOD_STRIP=1`. Stage the Wi-Fi and calibrated speaker
overrides as in [the locked builder](../armada/early-boot/build-locked-kernel.sh).
Build the private initramfs with `--efi-root-config --external-firmware
--external-speaker-calibration --diagnostic-console`, set INITRAMFS_SOURCE,
run olddefconfig and relink Image. Verify the embedded archive and follow
the [numbered entry procedure](../armada/early-boot/README.md#versioned-lab-entries).
This local diagnostic image exposes an administrator console over USB.
Keep it out of published assets.

| Local output | SHA-256 |
| --- | --- |
| Embedded config | `a77de17e1836b862c7327eed6a4480f257850266f96031e3f268b2f921a5c5a4` |
| Embedded initramfs | `02add0c7556b2947029a5d6b7e271ecd33d46835db8f98ed2a68998fe6dd5c98` |
| Final Image | `2917abbb45821bb9dfbad5fef354a9f1ff15fe352fe55b2d80dd125eaae539a4` |
| NativeTest191.efi, 12,800 bytes | `b50aa709fdc0506300bfc0c1fb538e430863aee51be2c4029ed0e79919203044` |
| NativeTest191.img, 87,699,456 bytes | `014da918f253da9f3f2b1b5cf790e57db6971ab7ed2ec48b5ae5fb460dfd92f5` |
| kernel-modules.tar.xz | `e5d2d6f46c6ce543fd91387a8d10e6fa7db3acf439092461f1eb951026004c7a` |

After owner approval, added only the two boot files on sda16 and
`/usr/lib/modules/7.4.0-rc1-opd2515-maint7` on sda17. Read-only remount
verified both boot files and all 1,771 module and index files. The #188
pair, shared DTB and device inputs stayed in place. Direct BDS boot
reached KDE on #191. At that point #188 was still available. See the [later cleanup](#nativetest193-installation).

- Serial showed both GuestOS SquashFS mounts and their merged FEX Mesa
  overlay. Both FEX registrations were enabled and /dev/ntsync existed.
  SteamOS Manager was running with its tracefs instance and OOM event enabled.
- Powerd was running, PSI and child cgroup clamps were present, sched_ext
  showed disabled. Wi-Fi was up and one Bluetooth device connected. The
  owner confirmed touch, Bluetooth mouse, speakers and Steam store/community.
- The old swap service is still installed. Swap was active at 8 GiB and
  /tmp mounted. Ordering cycles were logged. Systemd reported degraded with
  zero failed units. The cause of that state has not been isolated.
- BlueZ reported unsupported RFCOMM sockets for file and message profiles.
  [#192](https://github.com/Axiang-dev/oppo-pad-mini-linux-kernel/commit/878c05fcd3d7c5ef927669ef1baabd22b836ef3d)
  matches the Armada module setting. Its object compiled locally.
  [Full build](https://github.com/Axiang-dev/oppo-pad-mini-linux-kernel/actions/runs/52085420099).
  No #192 hardware test yet. Hub reconnects, suspend and gameplay need
  separate #191 checks.

## Combined desktop candidate 193

On #191 the serial journal reported missing modules iio_trig_hrtimer,
rsinput, retroid and mangmi_pocket_max. Fedora's dist-alsa.conf chains
snd-pcm to snd-seq. A dry run could not resolve snd-seq even though the
owner confirmed speaker playback. These findings do not explain past USB
or display faults.

[Kernel 422660ee3](https://github.com/Axiang-dev/oppo-pad-mini-linux-kernel/commit/422660ee351659db108a4a017fee48026c821a2e)
retains #192 RFCOMM. Five independent changes cover ALSA, the IIO trigger,
RNDIS host, file-backed EROFS with Unicode, and SMB clients without legacy
dialects. The [single combined build](https://github.com/Axiang-dev/oppo-pad-mini-linux-kernel/actions/runs/52086306070)
targets 7.4.0-rc1-opd2515-maint9. The tablet skipped #192. See the [#193 installation](#nativetest193-installation).

Local Ubuntu x86_64, ARM64 GCC 13.3.0, KBUILD_BUILD_VERSION=193 and empty
LOCALVERSION. Clear external firmware and initramfs settings as in build-ci.sh,
run olddefconfig and tools/opd2515/check-armada-config.sh on the result.
Individual removals of SND_SEQUENCER, IIO_HRTIMER_TRIGGER, USB_NET_RNDIS_HOST,
EROFS_FS, EROFS_FS_BACKED_BY_FILE, UNICODE, CIFS, CIFS_ALLOW_INSECURE_LEGACY
or BT_RFCOMM settings were all rejected. The following object build passed.

```bash
make -s -j8 O="$out" -o "$dtb" sound/core/seq/ sound/core/seq_device.o \
    drivers/iio/industrialio-configfs.o drivers/iio/industrialio-sw-trigger.o \
    drivers/iio/trigger/iio-trig-hrtimer.o drivers/net/usb/rndis_host.o \
    fs/erofs/ fs/unicode/ fs/smb/client/
```

| Local input or output | SHA-256 |
| --- | --- |
| Board defconfig | `1ab49ab20522959a5bca34cbabdb174b4adb879d96204410bb7ab735c57eefc8` |
| Effective compile config | `5c1c6593f2fe14c4485166164eee5a1c33baf39413131b61b91fe9b317d5d0f9` |
| [Comparison](opd2515-armada-193.txt) | `0cbc8e25c7b5dac4d36a9e5fcdd4cfc66731b96d307c65a94ef1974f0ffdc366` |
| Staged handheld list | `c0631e1043f36c2c10183a2fffc4d02217831f3f583df0bb0903fb7176331c74` |
| Staged swap service | `3832bf28a4595b7eb1be596c83ce8a1712966c675a2d60582b6f4fb39e93f9ed` |

System commits 59e8a79 and adaa5fe were tested separately. In an isolated
copy of the locked Armada files, repeated profile staging kept the vendor
file intact. systemd-analyze cat-config selected the tablet override with
four external HID modules and cpufreq_conservative. InputPlumber retained
its timer request. Six profile tests, four Gamescope presets and ten game
launch cases passed offline. The swap test replaced stale units twice in
a partial add-on and a complete fixture. Both the sample and the pinned
tmp.mount graphs passed and detected the original cycle when reintroduced.

On hardware check module lookup, actual input and playback, swap ordering,
radio wake, hub reconnects and Steam separately. The boot pair and modules alone cannot update files under /etc.

### GitHub build results for 192 and 193

Both ARM64 builds passed on the alignment branch. The job logs show
the expected release names without a trailing plus. GitHub supplied the
following ZIP digests. They cover the CI downloads, not the local EFI files.

| Build | Module directory | Modules | Artifact ID | GitHub SHA-256 |
| --- | --- | ---: | --- | --- |
| [#192](https://github.com/Axiang-dev/oppo-pad-mini-linux-kernel/actions/runs/52085420099/job/161051661397) | `7.4.0-rc1-opd2515-maint8` | 1,759 | 17968925266 | `1c796be58b253131889505624d2c21c05e48b2f83f5ea9d56826ba7c6f712926` |
| [#193](https://github.com/Axiang-dev/oppo-pad-mini-linux-kernel/actions/runs/52086306070/job/161054453129) | `7.4.0-rc1-opd2515-maint9` | 1,772 | 17968447086 | `06fd284400341b3fa357d3c52d4110b2856dc20916a6db4ba6248f11889e266d` |

The local #193 build uses the same kernel revision and matches the module
count and release. It also contains the test initramfs and device overrides.
Skip a separate #192 installation because #193 includes the RFCOMM change.

### Local #193 test package

The local build reused #191's object directory with the same toolchain,
the #193 configuration above and the unchanged board DTB. After building
Image and modules, run modules_install with INSTALL_MOD_STRIP=1. Apply the
runtime speaker calibration patch to the staged sources and rebuild the
external modules. Follow the [#191 initramfs recipe](#native-test-191)
with a new output directory and entry name NativeTest193. The device
initramfs includes the private diagnostic console. Do not publish it.

| Verified local file | SHA-256 |
| --- | --- |
| Final Image | `8418694751722a033243d52a73dd67a9e534ac51089597617351d62cd9d3e600` |
| Embedded configuration | `4a6c9f02cddd518d29bf8ac2bd69685b388f81892bec71cd2ebf155cc8005857` |
| Embedded initramfs, uncompressed | `fa9ef7129ac361f446b8dbca65b16840a5cf1cce385627401be48525e347dd4d` |
| NativeTest193.efi, 12,800 bytes | `228e1d45f352c9a67e3223c11fbb839f28ce87656c3d4b99cacd5a6965e2f6bf` |
| NativeTest193.img, 87,764,992 bytes | `42d3cd8cad054aa390fe48138b1bd13e3f0ad2b81872f26f01ccbbf3877c96ba` |
| Shared NativeRadio.dtb | `ff9bd9c76ed3e63fb4957e2641d4c5425027bc5da4113742f3c3e6bf3d61dc7f` |
| kernel-modules.tar.xz, 18,137,292 bytes | `5f4de15654f43cd97e494c20bbc9d2540e783835ac1fc117725c765692cebc33` |

The embedded config and decompressed initramfs matched their inputs.
The shared DTB matched #191. Unpacking yielded 1,772 modules and 1,785
regular files including indexes. All matched staging. The [offline check](../tests/check-armada-desktop-modules.sh)
resolved 17 requests to 41 distinct objects with matching vermagic. #191
failed seven requests. A test copy with a missing IIO dependency exposed
a kmod diagnostic with zero exit status. The check now rejects that case
and a copy containing an object from maint7. No tablet writes or boot tests
were part of this build.

## Versioned radio EFI entries

The [packaging command](../armada/early-boot/README.md#versioned-lab-entries)
now accepts numbered lab names without patching the builder locally.
`python3 -B tests/check-native-test-entry.py` tests missing templates,
malformed names and the existing boot modes. On the Linux build host, extract
the kernel payload from the verified #188 image using the little-endian
length at offset 8 and payload offset 4096. Packaging it as NativeTest188
with the pinned EDK II headers and DTB reproduced the installed IMG and
radio DTB byte for byte. The EFI matched after excluding the four-byte
PE timestamp. The [lab script](../scripts/stage-armada-efi-lab.py) lists
the live #188 hashes. The tablet still uses #188. No ESP writes in this test.

## Armada desktop kernel and swap order

On the #188 KDE session, a short file syscall trace of steamos-manager
26.4.1 in root mode showed ENOENT creating
`/sys/kernel/tracing/instances/steamos-log-submitter` followed by EPERM
creating `/sys/kernel/tracing`. The running kernel had no tracefs in
`/proc/filesystems` and FTRACE was disabled. This was independent of
GuestOS compression. The transient tracer was removed. The
[#191 source](https://github.com/Axiang-dev/oppo-pad-mini-linux-kernel/commit/eb9ed880841de3d5cb6b3a071ecc426b6b6197e1)
enables tracefs and event support without relaxing service permissions.
Local `aarch64-linux-gnu-nm` on `mm/oom_kill.o` showed both
`event_mark_victim` and `__tracepoint_mark_victim`. Confirm the mount,
OOM event files and manager startup on hardware before closing this issue.

The same host and upstream inputs as the #190 audit were used with
pahole 1.25 and KBUILD_BUILD_VERSION=191. Resolve the board config with
the input clearing commands in `tools/opd2515/build-ci.sh` followed by
`make O="$out" ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- olddefconfig`.
The [comparison procedure](opd2515-kernel-config.zh-CN.md) produced the
[local report](opd2515-armada-191.txt).

| Local input or output | SHA-256 |
| --- | --- |
| #191 resolved CI settings | `38e10f4132fe655d0eff4897b4054462eab0d302b49a5e5d7eb5678c67622907` |
| #191 difference table | `6161590089998b22f45d1ab80a975f37d20a4304ce9823f6aa489abf04b07a9f` |

`tools/opd2515/check-armada-config.sh "$out/.config"` passed 79 option
checks and the forced command line check for `psi=1`. Removing tracing,
UTF-8, BTF, group clamps, nft_ct, IPv4 policy routing or the PSI argument
in separate config copies triggered the intended failures. Targeted ARM64
builds passed for tracefs, SquashFS, exFAT, NTFS3, UTF-8, scheduling,
BTF, memory reclaim, huge pages, dual-stack rules, WireGuard and netfilter.
See the [full build job](https://github.com/Axiang-dev/oppo-pad-mini-linux-kernel/actions/runs/52059499326).
A compile artifact lacks the device initramfs and installed module tree.
Use a separate maint7 module directory with a matching boot pair. Keep
the working #188 boot path and the system lock unchanged.

The #188 journal also showed a cycle from local-fs.target through tmp.mount,
swap.target and the tablet swap preparation service back to local-fs.target.
[The service change](https://github.com/Axiang-dev/oppo-pad-mini-linux/commit/c6b01e1)
keeps the path mount requirement and waits for root remount. Run
`bash tests/check-opd2515-swap-order.sh "$root/usr/lib/systemd/system/tmp.mount"`.
The isolated graph passed with both the fixture and Armada's unit, then
failed as expected with the old ordering. The check substitutes a no-op
for swap creation. Verify 8 GiB active swap and /tmp on the next staged
system separately from the kernel test. No partition changes were made.

## Armada EFI lab

For offline staging, use [armada-boot-0.8.efi](https://github.com/armada-os/armada-efi/releases/tag/0.8)
from [686f700](https://github.com/armada-os/armada-efi/blob/686f700db2f7ee9cd9ae31649b390ba111e74e42/src/main.rs),
the dtbloader and systemd-boot binaries in Armada 20261109.dfed5d6,
the [compiled board DTB](#wcn7750-board-supplies), and the existing #188
resume lab files. Read-only ColorOS inspection matched the EFI, img and
NativeRadio.dtb hashes to the resume build. The earlier serial build uses
the same filenames but different hashes. The five radio file sizes passed.
The ESP contained a default EFI path and another OS tree. Preserve both. Use a fresh local directory. Never point this at a mounted ESP.

```bash
python3 tests/check-armada-efi-lab.py
python3 scripts/stage-armada-efi-lab.py --manager "$manager" --rootfs "$rootfs" \
    --board "$board_dtb" --native "$native_dir" --radio "$radio_dir" --output "$new_dir"
```

The [script](../scripts/stage-armada-efi-lab.py) pins SHA-256 for the three
native inputs and four copied files. The BLS entry hashes to
`8a36c2e14e7b2e4f85fa74b9ab0bed16b1a0f875ffd3112bc563bb4d047e3082`.
Two Linux host runs produced identical trees. Wrong DTB, missing local
firmware and existing output were rejected. Radio checks cover size and
presence only. No firmware or debug loader is copied into the delta.
This test cannot establish GBL protocol compatibility, variable persistence,
actual systemd-boot selection or direct Linux EFI handoff. Follow the
[staged plan](opd2515-upstream-plan.zh-CN.md#官方-efi-重构) before device work.

### Lab ESP readback

On OPD2515 in ColorOS the five target paths were absent. The installed
bootloader-update service and bootc update timer were masked. After owner
approval the five staged files were added to armada-esp, with ArmadaLab.efi
last. After unmount and read-only remount all five hashes matched. The
default EFI executable, UniXNU executable, #188 resume pair, NativeRadio.dtb,
five radio files and ArmadaRoot.cfg retained their hashes. The early boot
script reads ArmadaRoot.cfg to bind the root partition. Keep all nine
pre-existing Armada files for this stage. No rootfs writes. The first manual boot follows.

### First Armada menu boot

The owner selected ArmadaLab.efi in BDS, saw the official Armada menu
and confirmed with the power button. COM20 then reported #188 maint4,
the OPD2515 model and root on sda17. The Wayland session was active with
KWin and Plasma running and DSI enabled. Wi-Fi was connected, Bluetooth
powered, the speaker card registered and USB configured. Input and audio
playback were not exercised. The configured BLS entry hands off to #188.
This validates one manual menu boot. It does not establish direct EFI Stub
boot, automatic selection, persistent EFI variables or #189 behavior.

The default graphical.target was inactive despite the live session.
GuestOS could not mount its zstd-compressed filesystem. steamos-manager
reported operation not permitted. A tmp.mount and swap ordering cycle was
logged, though tmpfs, the X11 socket directory and 8 GiB swap were present
when inspected. Investigate separately from the EFI change.

## Armada device identification baseline

Direct device evidence on #188, before the [alignment work](opd2515-upstream-plan.zh-CN.md).
The device tree reports `OPPO Pad Mini OPD2515`. Running
`/usr/libexec/armada/device-env` on the tablet reported unknown ID and name,
empty SoC, core lists and GPU maximum, gamepad quirk `none` and suspend mode
`s2idle`. The online CPUs were 0–7. The two cpufreq related CPU lists were
0–5 and 6–7. These observations alone do not establish a tuning policy.

## OPD2515 profile in an isolated root

Direct device evidence using #188 and the locked Armada base on an OPD2515.
The system project started at `21fee2fc1ba53ac555f54226f29c2201865892cc`.
The upstream files matched the [pinned source](https://github.com/armada-os/armada/tree/dfed5d61e344c473c6e3c654f4090d7f618f3a5a/system_files/usr).

| Input or output | SHA-256 |
| --- | --- |
| Build lock | `e2b0f4223499c935c147dd44b9214a7b7dc604f97049d795b0e3c808b134ab7c` |
| Original device-env | `71794e9fda1455932e9026d8443eaf8fbf84c45eb3bd7f63560564495de5422e` |
| defaults.conf | `3e195ac299bfcb19ae6d09b13a456709052fdc9a981aa93c940494ca18e95f63` |
| stage-opd2515-profile.py | `47687a9c19160edea9cf78f8676facc7444d6c0a15f470db8287a17e19452297` |
| oppo-pad-mini.conf | `00769d39c7beba2fa457a7d0bfadf3cb884b07db7381743eb9715204a731e596` |
| Staged device-env | `2ed38cb86ef43faa461b1768ce1c0dd1c69c24f7ecdb479f5b442bb285deeeda` |

As the unprivileged desktop user, copy the original device-env, os-release,
defaults.conf and retroid-pocket-duo.conf into a temporary root retaining
their paths. Run `python3 armada/stage-opd2515-profile.py "$root"` twice.
Compare the original and staged scripts with
`ARMADA_DEVICE_DIR="$root/usr/lib/armada/devices"` and ARMADA_MODEL unset
to read the tablet's real DT. Repeat with ARMADA_MODEL set to each control.

Of 31 fields only ID, name and SoC changed, to `oppo-pad-mini`,
`OPPO Pad Mini` and `SM8845`. Retroid Pocket Duo, OPPO Pad Mini without
the suffix, OPPO Pad Mini OPD2515 Pro and unknown matched their previous
outputs. Repeat staging was byte-identical. The temporary root was removed
and the live script hash was unchanged. No image was flashed or booted.
Offline regressions use `python3 -B tests/test-device-profile.py`.

## Kernel comparison for the alignment branch

Source analysis using the complete commit graph from v7.4-rc1 through the
Qualcomm base and #188. The [inventory and commands](opd2515-kernel-delta.zh-CN.md)
cover 21 commits and 116 paths. Ignoring whitespace and blank lines leaves
112 paths. Eleven paths also changed between v7.4-rc1 and the Qualcomm base.
These counts describe source changes, independent of which drivers were loaded.
The kernel branch initially changed only the build instructions. The system
build lock continues to identify the #188 source.

## First kernel cleanup on the alignment branch

Local cross-compile, no installation. Kernel parent `e0dcb039a3d8b0a3275910dfb425db977961c736`
to [999c91115](https://github.com/Axiang-dev/oppo-pad-mini-linux-kernel/commit/999c9111568fe913c623651abf56181430ee34e2).
All five files now match `6a876df4686788cd39128b62d7fcbff62f39278f` exactly.
The original UFS clock call is preserved. The count against that base fell
from 116 to 111 files. No kernel lock or installed modules were changed.

On Ubuntu with aarch64-linux-gnu-gcc 13.3.0, use the config steps from
`tools/opd2515/build-ci.sh` through olddefconfig. The resulting .config SHA-256
was `2fcb1712045e7f1061c7a0b80b02cfc56384f3260e45444ce3dadabf3c9df16c`.

```bash
export ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- KBUILD_BUILD_VERSION=188
objects=(drivers/phy/qualcomm/phy-qcom-qmp-ufs.o drivers/ufs/core/ufshcd.o
         drivers/ufs/host/ufshcd-pltfrm.o kernel/cgroup/cpuset.o drivers/ufs/host/ufs-qcom.o)
make -s -j6 O="$out" "${objects[@]}"
(cd "$out" && sha256sum "${objects[@]}") > objects.sha256
sha256sum objects.sha256
```

The ordered manifest SHA-256 was `51f2a1b70d3bba7e2eaa1b9b7c30ea9ca9c3f4695eec5084c2b5db9da8f5a130`
before and `88bc2b72a7ac9c4fad3b1335cea9d093a8669a06c942eb1abf27b3db7d42e6c2`
after. Both builds were silent. The five .text sections and the disassembly
with relocations matched. The only changed section contents were line references
in __bug_table and initcall symbol names in .strtab. One whole object matched.
Checkpatch reported zero errors and warnings with `--no-tree --no-signoff`.
A complete kernel build and boot are still outstanding. Revert the single
cleanup commit to restore the parent sources.

## Interconnect trace cleanup

Source and object checks for [2c2805a99](https://github.com/Axiang-dev/oppo-pad-mini-linux-kernel/commit/2c2805a99389c169be776fc6200a1ce0e3fc7415)
against 999c91115. Removing 74 screen logging sites returns bcm-voter.c and
rpmh-rsc.c to the Qualcomm baseline. The initial interconnect task still
identifies the pending RPMh request on timeout. Neither the device nor the
system kernel pin was changed.

Use the preceding object test procedure with these objects in order.

```bash
objects=(drivers/interconnect/qcom/bcm-voter.o drivers/soc/qcom/rpmh-rsc.o
         drivers/soc/qcom/rpmh.o drivers/interconnect/qcom/icc-rpmh.o)
```

In separate output directories use `scripts/config --file "$out/.config"`
with either `--disable OPD2515_ICC_BOOT_QUIRKS` or `--enable OPD2515_VISUAL_ENTRY`
on the desktop configuration and run olddefconfig again. All four builds
including the parent comparison produced no compiler messages.

| Variant | .config SHA-256 | Ordered object manifest SHA-256 |
| --- | --- | --- |
| Parent desktop | `2fcb1712045e7f1061c7a0b80b02cfc56384f3260e45444ce3dadabf3c9df16c` | `b5582f4ef3f5ad117491875ab26d0aba4437ed69479d9d84ddcb8c8d334b06bb` |
| Cleaned desktop | `2fcb1712045e7f1061c7a0b80b02cfc56384f3260e45444ce3dadabf3c9df16c` | `21189280420f82fce8609c23528de19d3fb70f511432182c673216acb6b3f9b8` |
| ICC quirks off | `08203afd1be176189105dee2f3447504b98fa3d1b778d88905fafb8aeba5301b` | `c6af9716f76d2b99a81d3f149308ee4c1f969bd573a530c564b4488b546b20f5` |
| Visual diagnostics on | `4417aaeb3039a14a0bcf62e3e0e85fbd55b652e985c0fbaeaa8d19a783a0b408` | `21189280420f82fce8609c23528de19d3fb70f511432182c673216acb6b3f9b8` |

All desktop .text sections matched. The output of `aarch64-linux-gnu-objdump -dr`
matched after removing the filename heading and normalizing the renamed task
symbol. Checkpatch reported one file path advisory for the header replacement.
MAINTAINERS had no entry for that header. The diagnostic build loses these
specific messages. Revert this commit to restore them.

Source analysis of NativeRadio.dtb (SHA-256
`ff9bd9c76ed3e63fb4957e2641d4c5425027bc5da4113742f3c3e6bf3d61dc7f`)
using `dtc -q -I dtb -O dts` showed DPU port 0 connected to the enabled
DSI controller at 9ac0000. The second controller at 9ac3000 was disabled.
A runtime component trace was unavailable after COM20 disconnected.
The component fallback and the GPU load sensor remain in place.

## OPD2515 CPU presets

Inputs are the alignment branch at d46b828, desktop kernel #188, and
[Armada dfed5d6](https://github.com/armada-os/armada/tree/dfed5d61e344c473c6e3c654f4090d7f618f3a5a/system_files).
The earlier tablet reading showed policy0 covering 0–5 and policy6 covering
6–7, with reported maxima of 3321600 and 3436800 kHz respectively.
The board tree describes eight Oryon cores in two groups. The kernel reported
capacity 1024 for all eight. The policy maxima are observations, never tuning
inputs. The profile follows the locked device-env convention that BIG includes
PRIME. LITTLE, IRQ affinity and the GPU limit stay empty.

Run on Linux with an unmodified upstream system_files checkout. Only the
four exact files pinned in [the test](../tests/test-armada-cpu.py) are required.
Use an ordinary user. The script copies them into a temporary fixture.

```bash
python3 -B tests/test-device-profile.py
python3 -IB tests/test-armada-cpu.py "$armada_checkout/system_files"
```

Offline verification on Ubuntu, Python 3.12.3. The profile SHA-256 was
`406f4a037fa41e5594882ef7bfc21b758c9e861b1ad8fb83bcf596c0ccfd3de7`
and the staging helper SHA-256 was
`fe32bfc04c6aaa574f941acf5cd7541d5815ec93c2e0d65c3978b7f7e426e51f`.
Only the exact identity-only profile from d7fc96c may be upgraded in a cache.
A conflicting profile still stops staging.

The real device-env, armada_perf and launcher apply_perf functions ran with
a simulated eight-core host, mocked affinity writes and a mocked session socket.
All four Gamescope preset checks and ten game cases passed. Default settings
set no new Wine topology. BIG and ALL select 0–7. Empty LITTLE falls back to
all eight. PRIME selects 6–7 and requests `2:6,7` for Wine and Proton unless
overridden. Cosmos leaves the hard mask unrestricted. The test also covers
an explicit CPU list, a nonexistent core, disabling topology and a user override.

No Steam game, hardware performance or power measurements were made.
COM20 was unavailable. On-device checks should include previously saved
prime profiles. Selecting all clears a restrictive core preset. Revert the
CPU profile commit and rebuild from a clean base to restore identity only.

## WCN7750 board supplies

Source and compiled DTB check at kernel 378ab7b763d177058c4a6f28c233898bbc04b40d.
With ARM64_BUILTIN_FDT the kernel imports the bootloader memory layout
into the built-in tree. Use [verified-board.dts](https://github.com/Axiang-dev/oppo-pad-mini-linux-kernel/blob/378ab7b763d177058c4a6f28c233898bbc04b40d/tools/opd2515/verified-board.dts)
to check wireless nodes. The external NativeRadio.dtb alone lacks these nodes.
The six supply names match the board entry in hci_qca.c.

| Bluetooth | Wi-Fi | Regulator provider |
| --- | --- | --- |
| vddio | vdd-1.2-io | d/ldo3 |
| vddaon | vdd-1.8-io | d/ldo2 |
| vdddig | vdd-cx-mx | d/smps2 |
| vddrfa1 | vdd-1.8-xo | d/smps4 |
| vddrfa2 | vdd-1.3-rfa | f/smps4 |
| vddipa | No Wi-Fi reference | d/smps3 |

```bash
dtc -q -I dts -O dtb -o "$work/board.dtb" "$kernel/tools/opd2515/verified-board.dts"
bash tests/check-opd2515-radio.sh "$work/board.dtb"
```

DTC 1.7.0 produced SHA-256 `91e42c47b51c7e12d86aee67d7235e5d8f7a11d7cdcf88ab8a814830130cfbf3`.
The check resolves regulator references by node path.
Local negative tests rejected a missing supply, a misdirected Wi-Fi reference,
an extra BT supply, disabled Wi-Fi and the EFI template. This does not prove
physical voltage, sequencing or suspend behavior. No changes to the radio
driver, regulators or installed device were made.

## Evidence classes

Every statement must identify one of these classes:

1. Direct device evidence
2. Controlled exclusion
3. Source-analysis conclusion
4. Unverified hypothesis
5. Corrected or superseded historical conclusion

See [evidence.md](evidence.md) for the current classification.

## Preview 2 maintenance candidate

- Source analysis. Preview 2 put the persistent desktop's entire `/usr` behind
  a RAM overlay to stage speaker services. The candidate stages their units
  and helpers in `/run` and installs the two OPD2515 ALSA configuration files
  at their standard paths. A two-boot simulation with the release's ARM64
  BusyBox confirmed that a test installation under `/usr` survived.
- Controlled comparison. Reconstructing five speaker driver sources from the
  pinned kernel and a small patch produced byte-for-byte matches against the
  files shipped in the Preview 2 source tree. The existing installation-time
  speaker calibration still uses the owner's tablet data.
- Source analysis. The initial #185 configuration disabled the early display
  instrument and used the existing Novatek panel driver. USB host-role polling
  in that build had a five-second limit per attachment. The temperature gate, 500 mA
  limit, and firmware acknowledgement still control hub power.
- Host protocol tests. Bluetooth initialization handles an existing address,
  matches replies to the onboard controller, writes the address when it is the
  only missing option, and verifies the address after controller enumeration.
- Direct device evidence. The #185 candidate's first boot stopped before Linux
  ran. EFI returned `Not Found` during its radio firmware preflight after the
  five `Radio-*` files were removed. All five files were restored from the
  tablet's original ColorOS collection and verified after remounting the EFI
  partition. The complete maintenance entry requires these five files along
  with `NativeArmadaMaint.efi`, `NativeArmadaMaint.img`, `NativeRadio.dtb`, and
  `ArmadaRoot.cfg`. The installer already stages the same radio files for the
  public entry.
- Direct device evidence. On retry, the EFI radio preflight, kernel CRC and
  radio archive creation succeeded. The display stayed on the EFI handoff
  message and Windows did not enumerate the Linux USB console. On return to
  ColorOS, its retained console log did not identify the maintenance kernel.
  EFI prints the handoff message before calling `ExitBootServices`. The last
  kernel stage reached remains unconfirmed.
- Controlled comparison. A second #185 build toggles only
  `CONFIG_OPD2515_VISUAL_ENTRY` to match Preview 2. The initramfs and
  `NativeRadio.dtb` match the first candidate byte for byte. The replacement
  EFI and image retain the `NativeArmadaMaint` entry name. Both files and
  their EFI dependencies passed readback.
- Direct device evidence. The owner confirmed the comparison build reached
  the desktop and reported Bluetooth unavailable. The later serial test below identified the Bluetooth failure.
- Direct device evidence. The owner also reported that the USB keyboard and
  mouse stopped working on the second hub insertion. A local diagnostic image
  replaces the same EFI entry. Its initramfs differs from the desktop comparison
  only by enabling the USB serial shell. The image and all EFI dependencies
  passed readback.
- Direct device evidence. COM20 provided a shell on #185. Bluetooth firmware
  initialized, but the address helper failed with `ENOMEM`. An unconfigured
  controller's `Read Controller Information` request returned zero bytes from
  the send syscall and queued an `Invalid Index` status. The helper now sends
  each management packet once and reads the status. After restarting the
  service, it verified the onboard address and BlueZ reported the controller
  powered on. The owner confirmed Bluetooth worked. The USB hub failed on
  the third insertion. No serial log was captured for that insertion.

### Maintenance #188 Bluetooth suspend

During a #187 sleep transition the kernel reported an unhandled interrupt
on the Bluetooth UART at `898000.serial`. The stack included
`uart_suspend_port` and `qcom_geni_serial_suspend`. The kernel disabled IRQ
159 on that boot, followed about two seconds later by an HCI command timeout
(`0x0c01`). The IRQ number can change across boots.

[Kernel change](https://github.com/Axiang-dev/oppo-pad-mini-linux-kernel/commit/6a01831b7)
masks the OPD2515 WCN7750 serial interrupt while the serial core suspends the
port. A normal shutdown keeps its own mask until startup. The early wake
return restores the previous interrupt depth. The separate wake IRQ is
unchanged. The race is a working explanation for the earlier failure.

The repository scan matched 57 files by board and panel identifiers before
the change. Targeted review also covered serial core and GENI. This build
removes numeric stage markers from generic init and cpusets and reduces
routine GMU logging. It retains display handoff, audio overrides and the
#187 USB retry logic. The scan cannot identify every unlabelled vendor change.

Local ARM64 build, embedded configuration and initramfs checks, EFI pair and module checksums, USB CID simulation, Bluetooth address tests and service staging from both source and cached seed passed. These checks do not exercise physical suspend.

#### Device observations

On OPD2515, the diagnostic build of kernel `378ab7b763d177058c4a6f28c233898bbc04b40d`
with system sources `04467af997e8acf3a75dee3277dbafb1adb6cb59` reported
`7.4.0-rc1-opd2515-maint4` (#188). The private build used
`build-initramfs.py --diagnostic-console`, `make Image` and
`build-boot-pair.py --entry-name NativeTest188`. SHA-256 values for this boot:

| File | SHA-256 |
| --- | --- |
| Embedded configuration | `94e42110e2f2fa8aae73bf9bb01d3fe8957671e543a9d54a81d1a0a0b93623f2` |
| NativeTest188.efi | `e84bae015e6df4765c10fced6557175ee295b0546c98eb2e7cc3cc725a108a1b` |
| NativeTest188.img | `e6160b1c75486577868246faccb6936c30be884f00dfb13dad4755e0dd49139f` |

The same boot recorded three s2idle cycles and zero suspend failures.
IRQ 159 reported zero unhandled interrupts at all three wake checks. No HCI command
timeout or IRQ shutdown appeared. A frame reassembly error at 5.61 seconds
preceded successful UART setup. The owner confirmed mouse input after wake.
Later samples showed a disconnected paired device and repeated HID registration.
Continuous connectivity remains unverified.

Windows could enumerate COM20 but writes timed out. Restarting the tablet
console service restored access. The previous service state at failure was
unknown. The diagnostic candidate retries shell exits and queues a restart
of an active console after systemd suspend. The public boot still masks
the console. Run `bash tests/test-diagnostic-console.sh` to verify both paths.

On the third cycle, the diagnostic rules from `7ad13ab` were loaded into
`/run/systemd/system` on the same boot. Suspend exited at 3754.060 s.
The console became active at 3754.099 s with a new PID (67118 to 68731).
COM20 accepted commands without manual recovery. The mouse registered at
3765.980 s and the owner confirmed input. A later snapshot showed no active
Bluetooth connections. This verifies one runtime recovery. See the next boot below.

#### Rebuilt #188 diagnostic pair

With the same kernel and build commands as above, system commit
`7ad13ab574967f22b64a1674ebdd6284c98b1100` adds the console recovery rule
to the initramfs. The two files were staged under `EFI/Armada` on
`armada-esp` and verified before and after replacing the original pair.
The device tree, radio files and root filesystem image were unchanged.

| Diagnostic artifact | SHA-256 |
| --- | --- |
| Configuration | `ed873a58d36991705306ec3110e7a715f9666def02e1596849ae7bb588757500` |
| Initramfs | `08a4490b7628aefe41236773b6d826045e31ab310e05cc33b98cefe933be75e6` |
| NativeTest188.efi (12,800 bytes) | `a9ebae1b3747a7ad22f0f8dba4929c45024c1540a1269856eb3d4e5aa8aee895` |
| NativeTest188.img (68,100,096 bytes) | `ae5aed7542380bb61fe398676376ab4895923bdb68fd6a91e795e30c930c153e` |

After reboot the tablet reached Plasma with a new boot ID and zero
suspend attempts. COM20 accepted commands. Before any runtime edits,
systemd reported `Restart=always` for the console (PID 1410) and the
`opd2515-console.conf` drop-in under `/run/systemd/system/systemd-suspend.service.d/`.
The Bluetooth controller powered on. A frame reassembly error at 5.364 s
again preceded successful UART setup at 6.552 s and 8.796 s.

The first s2idle cycle on this boot exited at 101.576 s. The console was
active at 101.617 s (PID 5262). COM20 answered directly after re-enumeration.
The mouse registered at 101.956 s and the owner confirmed Bluetooth input.
IRQ 159 had zero unhandled interrupts. Physical cable removal remains untested
on this build.

**Display and desktop regression.** The owner saw the screen briefly light
and go dark, then needed several power key presses. Logind saw the first
short press at 101.567 s just before suspend exit and further presses from
104.573 s. Only one sleep cycle was recorded. KWin logged an atomic commit
failure (EBUSY) before suspend at 95.104 s. Causality is unknown.

The desktop selection rectangle persisted after release with both touch
and mouse. Restarting only the desktop shell in the unlocked session
(`systemctl --user restart plasma-plasmashell.service` as the desktop user)
restored normal release behavior per the owner. Plasma Desktop 6.8.2
FolderView.qml hides and destroys the rectangle on animation completion.
Whether that callback ran is unknown. This recovery does not establish
a permanent fix or explain the initial screen blanking.

### Maintenance #187 device tests

The local USB console variant reached Plasma twice with the visual probe off.
A test executable under `/usr/bin` survived reboot with its SHA-256 intact.
A fresh package install still needs testing. Bluetooth timed out on command
`0x0c01` during a sleep cycle and failed subsequent QCA version reads. After
reboot the controller was off. A manual power-on restored a connection.

On two unsuccessful hub tests, a CID notification arrived but all
three early CID reads returned zero. Holding DWC3 active did not prevent
the failure. In one case a manual check about 113 seconds after the notification
returned one. A firmware detection request then restored the keyboard and
receiver. The physical insertion time was not measured.

[Follow-up module 54b438a](https://github.com/Axiang-dev/oppo-pad-mini-linux-kernel/commit/54b438a9cd117b42ba7206d1fce18083b9506f90)
keeps the same module ABI and adds bounded retries on zero replies only.
A host simulation reproduced late readiness and tested cancellation on
connection changes or errors.

The tablet loaded the replacement module on the next boot. Its running build
ID matched `60242542bf317e844cd4d6e3ff27a7b8c9fef16f`. The owner confirmed
Bluetooth mouse operation and three successful hub tests. All three enumerated
the VGN N75 keyboard and Logitech receiver without manual intervention.

| Cycle | First CID notification (seconds since boot) | Driver redetection | Firmware power acknowledgement |
| --- | --- | --- | --- |
| 1 | 95.677 | 108.003 | 108.341 |
| 2 | 126.185 | None | 140.412 |
| 3 | 158.304 | 182.753 | 182.968 |

Each first CID event followed detachment by almost exactly ten seconds.
It does not establish when the plug was inserted. These tests cover repeated
USB connections while awake. Bluetooth recovery after sleep remains open.

### Maintenance #187 host checks

[Kernel 4cd21aa](https://github.com/Axiang-dev/oppo-pad-mini-linux-kernel/commit/4cd21aa169e20582faa131ed8f872c7a0c313f16)
uses module release `7.4.0-rc1-opd2515-maint3` on the existing test branch.

- Host build. The embedded config disables the visual probe and the linked
  kernel retains the interconnect protection symbols. The driver core, memory,
  UFS and DWC3 paths no longer carry the visual markers. Verify cold boot
  because an earlier build stalled before the interconnect split.
- Host simulation. Ten cycles using the C driver functions and mock timers
  covered missing firmware detach, a new CID check, timer wrap and the
  five-second role deadline. UCSI disconnect clears a stale power request.
  The loader prefers the new enable option and supports Preview 2. Firmware
  transaction timeouts still block retries because late replies are ambiguous.
  Test hub-at-boot, repeated insertion and USB device mode.
- Source comparison. All 238 startup commands match the old panel stream.
  Startup timing stays unchanged. Shutdown now sends two DCS commands with
  10 and 120 ms waits. Test sleep and wake at 120 and 144 Hz.
- Packaging. EFI, initramfs, config and module archive passed host checks.
  Both staging paths installed matching services and 1,735 readable module
  files and indexes each. Verify RPM persistence, audio and Bluetooth after
  reboot before merging. No tablet write or release update was performed.

### Maintenance #186 host checks

The test branch pins [kernel e6f70be](https://github.com/Axiang-dev/oppo-pad-mini-linux-kernel/commit/e6f70bedd99b9fb598ec5d89439db1a4af1ae963)
with module release `7.4.0-rc1-opd2515-maint2`. The host built the ARM64
image, modules and EFI pair. The embedded config and initramfs matched their
inputs. The serial shell is disabled. The tablet still runs #185.

| Area | Checked on the host | Remaining work |
| --- | --- | --- |
| Software persistence | Persistent startup leaves `/usr` on disk. The two-boot simulation passed. | Install an RPM and check its executable and speaker playback after reboot. |
| Boot diagnostics | Interconnect protections compile independently of the visual probe. The old register dump is gone. | The probe is enabled after the #185 boot stall. It can clear 43 MiB of splash memory. Compare cold boots before removing remaining hooks in driver, memory and UFS code. |
| USB | The driver and loader match Preview 2. This restores `opd2515_otg_trial=2` and removes the #185 timeout. | The 5 ms host-role retry still lacks a deadline. Capture attach, detach and firmware status through repeated hub connections before changing recovery logic. |
| Audio and Wi-Fi | Build-time patches reproduce the five audio sources and 104 Wi-Fi files byte for byte. | Speaker overrides, calibration and startup coordination remain necessary. Test automatic audio startup. |
| Panel | The unused XN254 driver was removed. Novatek remains active. | Duplicate initialization data remains inside the driver. The occasional wake corruption is unresolved. |

Both source and seed staging produced matching Bluetooth and gamepad services.
All 1,735 files in each staged module tree had mode 0644. Test automatic
Bluetooth startup and controller input after a cold boot. Keep ColorOS Normal
Boot available. A matching boot asset set is required before building a new
release image. Preview 2 remains pinned to its own artifacts.

## ArmadaOS installer build verification

- Rootfs Preview 2 candidate combined the [cloud boot assets](https://github.com/Axiang-dev/oppo-pad-mini-linux/actions/runs/51073441952)
  and [cloud rootfs](https://github.com/Axiang-dev/oppo-pad-mini-linux/actions/runs/51276990800)
  built with kernel commit `a47efd7`. The installed 32 GiB ext4 image
  matched SHA-256 `df646774459da00f4e267c356fa3f457dd46c8148b6fb83a1d771f7d82ee6c28`
  during readback. Both filesystem checks and the locally collected
  firmware overlay checks passed. The owner approved removing three
  conflicting EFI files after saving copies on the host. The installer
  verified all matching EFI files after remounting. Device boot and
  peripheral checks are separate from these installation checks.
- Preview 2 device boot: on the freshly installed candidate, the owner
  confirmed touch input, internal speaker playback and Bluetooth mouse
  input. The USB keyboard and mouse worked and resumed after unplugging
  and reconnecting the hub.

- Device install test: Rootfs Preview 1 used the four publicly downloaded
  parts and the Windows installer from release tag `opd2515-rootfs-preview1`.
  The installer verified the five pinned boot and support assets from a local
  cache, then collected firmware, speaker calibration and Bluetooth identity
  from the test OPD2515 running rooted ColorOS 16.0.10.500. The existing
  `armada-esp` started with an empty `EFI` directory. The published Agent's
  `Prepare`, `Plan` and `Install` path matched the full 32 GiB readback to
  the release digest, passed both ext4 checks, verified the device firmware
  and verified all ten EFI files after remounting.
- Device owner report for the installed Preview 1 image: the desktop loaded,
  touch worked and Wi-Fi connected. Bluetooth was unavailable. A keyboard and
  mouse connected through the USB hub did not respond, and the keyboard light
  stayed off. The host detected the USB serial device after the data cable was
  reconnected. The release disables the diagnostic console.
- Device return and journal check: after the owner selected BDS Normal Boot,
  ColorOS reported boot completion over ADB. A read-only Armada mount
  provided the persistent journal. The first QCA UART probe returned
  `-ENOENT` for `qca/ornbtfw10.tlv` around 0.4 seconds. The address setup
  service exited around 6.2 seconds. QCA UART setup succeeded around 7.7
  seconds, then BlueZ reported repeated `Invalid Index (0x11)` errors. USB
  UCSI reported `OPD2515 OTG trial 2 armed`. DWC3 later reported
  `port-1 HS-PHY not in L2`. The journal did not show hub enumeration.
  The causes of the early firmware lookup failure, BlueZ errors and USB
  host-mode failure remain open.
- Source follow-up: the published EFI loader writes the radio archive bounds
  to `/chosen/linux,initrd-start` and `/chosen/linux,initrd-end` in the
  incoming device tree. The released kernel switches to its built-in tree.
  Its OPD2515 handoff only imports memory nodes and reservations, so the
  external archive bounds are lost. The released image config confirms
  `CONFIG_ARM64_BUILTIN_FDT=y`, built-in QCA UART support and an empty
  `CONFIG_EXTRA_FIRMWARE`. This explains the first missing-firmware error
  before the Armada root is available. It does not establish the cause of
  the later BlueZ errors.
- Host check: Kconfig accepted modular Bluetooth UART and QCA helper support
  on the locked #184 source with the existing serial-device support enabled.
  USB DWC3 and UCSI settings stayed the same. A Bluetooth candidate can defer
  the controller's first probe until the firmware installed on the Armada
  root is accessible. The generated config has not been boot-tested.
- Device test: after a further boot of the unchanged Preview 1 kernel,
  a local key-authenticated SSH service reached the Armada desktop over
  Wi-Fi. With the user-confirmed hub attached and keyboard input still
  failing, Type-C reported the device and sink roles. The OTG output
  indication was zero, and sysfs listed no USB devices. A DWC3 HS-PHY
  warning appeared again. This isolates the observed hub failure to a
  stage before USB device enumeration. BlueZ showed the onboard adapter
  with `Powered: no` and `PowerState: off-enabling`.
- USB control on the same tablet: reversing the hub's USB-C plug still
  left no Type-C partner or enumerated USB devices. Replacing the hub
  with a direct PC cable on the same Armada boot added a Type-C partner,
  reported both power supplies online and put the USB gadget in
  `configured` state. Windows detected COM20. The owner then confirmed
  that the same hub, keyboard and mouse worked in ColorOS. This
  narrows the Armada failure to the host connection path.
- Read-only comparison in ColorOS: the Preview 1 kernel payload matched
  the prior locally assembled `NativeArmadaLocal` payload byte-for-byte.
  The installed four OTG-related modules, two OTG loading files, two
  Bluetooth address setup files and five radio firmware files also
  matched the prior local rootfs. These checks leave initialization
  and role-transition timing open.
- Device owner report: starting the unchanged Preview 1 installation
  after a normal shutdown from ColorOS with the hub already connected
  reached the desktop. The same keyboard and mouse still did not respond.
  SSH confirmed that Type-C stayed in device and sink roles with no
  partner, no enumerated USB devices, and the OTG output indication at
  zero. The UCSI module reported trial 2 armed on that boot.
- Host test: a logging-only `ucsi_glink` module built with warnings as
  errors against the locked #184 source and its existing ARM64 output.
  Its module name, dependency list, alias, kernel version magic and
  undefined symbol list match the original. It logs UCSI notifications,
  connector status, the firmware OTG request and host-role waits.
- Device deployment: the owner approved temporary installation in the
  existing Armada root. Wi-Fi SSH transferred the module. Desktop sudo
  authentication permitted the atomic replacement. The original module
  was copied to `/var/lib/opd2515/usb-otg/ucsi_glink.original.ko`. Its
  checksum and the deployed module checksum both passed after syncing.
  That first replacement landed in the temporary /usr overlay and vanished
  on reboot. A temporary loader in the persistent root then selected the
  diagnostic module, with the original OTG loader preserved for rollback.
- Instrumented device test: the loaded module build ID matched the diagnostic
  artifact. The firmware OTG service reported online, and connector status
  reported disconnected during initial probing. A confirmed hub replug after
  resume produced no new Type-C, USB role, or USB bus event in the monitored
  window, and no connector-change or OTG attach request appeared in the
  diagnostic log. The port stayed in device and sink mode with OTG output
  reported as zero. This leaves the reason for the missing attach indication
  open, including whether firmware never sent it or GLINK did not deliver it.
- GLINK device test: a temporary receive-path logging module loaded with
  the expected build ID. During the confirmed hub test, the connector
  remained disconnected and no UCSI connector change appeared. One
  battery-manager notification appeared earlier in that boot. The probe
  records only the header, so that event cannot be classified as OTG.
  Direct PC attachment in the same boot produced GLINK UCSI notifications
  and a connected sink-side partner. The USB gadget stayed in default
  state, and Windows reported a device descriptor request failure.
- Later device test: the owner saw an unknown-device warning in ColorOS
  too. Reseating the PC cable cleared it. On a fresh Armada boot with
  the revised GLINK probe, the USB gadget reached configured state.
  After swapping the PC cable for the hub, GLINK received event 0x50,
  UCSI reported an attached source-side partner, and firmware confirmed
  OTG power. xHCI enumerated the hub, keyboard, and mouse receiver.
  The owner confirmed that both the keyboard and mouse worked on the desktop.
  Both diagnostic changes add logging only. This run demonstrates that
  the path can work and leaves the earlier intermittent failure open.
- Hub-only replug failure: after a confirmed OTG shutdown and a ten-second
  disconnect, the firmware delivered event 0x53 at replug. No event 0x50
  or connected Type-C partner followed in that capture. The user confirmed
  the keyboard and mouse stayed unavailable. An earlier recovery on this
  boot followed a PC connection and then a return to the hub, with event
  0x50, a source-side partner, power acknowledgement and USB enumeration.
  The related Iceland driver calls event 0x53 CID detection and reads CID
  status before handling a possible retry. The OPD2515 event semantics
  and firmware retry behavior have not been validated on this tablet.
- OPD2515 firmware test: the checked GET for CID status returned 1 while
  UCSI had no partner and the hub was connected but unpowered. The
  [OPPO Pad Mini charger driver](https://github.com/oppo-source/android_kernel_modules_and_devicetree_oppo_sm8845/blob/oppo/sm8845_b_16.0_pad_mini/vendor/oplus/kernel/charger/v2/charger_ic/oplus_hal_adsp.c)
  treats CID 1 as detected and uses the AP OTG enable property during
  initialization. Sending that property once on the still-connected hub
  succeeded. Firmware delivered event 0x50 about 264 ms after the reply.
  The existing driver confirmed OTG power and the user confirmed both
  keyboard and mouse recovered without unplugging the hub. The test
  module unloaded afterward.
- Host build: the automatic recovery candidate waits 500 ms after a CID
  notification while disconnected, reads CID, and asks the firmware to
  retry once when CID is 1 and the connector state still permits it. The
  existing role, temperature, and firmware checks still govern VBUS.
  Built against the locked #184 tree with warnings treated as errors.
  The patch applies cleanly, and the name, version, alias and dependency
  set match. The tablet loaded the expected candidate build ID. A cold boot
  with the hub connected, followed by a hub-only replug, still failed. No
  CID notification 0x53 or OTG attach request 0x50 was captured in that
  replug window, so the event-driven recovery did not fire.
- Follow-up candidate: with up to three CID reads at about 500 ms intervals,
  the first hub attachment returned CID 0, then 1. The retry was acknowledged,
  event 0x50 followed, and OTG power was confirmed. The next hub-only replug
  delivered the same CID event but returned 0 on all three reads and did
  not enumerate the hub. Automatic recovery is confirmed for one path,
  with the repeated replug regression and suspend tests still open.
- Audio regression observed during the USB candidate boot: PipeWire and
  WirePlumber were running, but the speaker setup exited when the stock
  snd_q6apm module was still in use. This happened during startup, before
  the USB hub test. Restarting only the existing speaker hardware service
  registered the ALSA card and restored the internal stereo output.
- The early module blacklist prevented the stock audio stack from being
  loaded in the next boot. The speaker startup guard then exited because
  /proc/asound/cards did not exist yet. Allowing the absent ALSA card
  list while retaining the check for an already registered card let the
  speaker service start from the current desktop and restore the stereo
  output. On the next normal boot with the temporary early blacklist and
  the updated service script, the ALSA card registered automatically and
  the owner confirmed audible playback. USB device mode was configured
  on the PC cable on that boot. The source initramfs change remains to
  be packaged and tested without those temporary overrides.
- On that boot the active USB candidate reported its expected build ID.
  The PC cable retained configured device mode and COM20 after an
  approximately 8.6-second s2idle cycle. The owner confirmed touch and
  audio after wake, then confirmed working input on three host-mode
  attachments including two direct replugs. The logs showed firmware
  power approval on all three. This series exercised ordinary attach,
  with no CID redetect logged. The earlier intermittent fallback cases
  remain open and the tested installation used temporary overrides.
- A second normal restart of the same test installation again registered
  the speaker card automatically. The release candidate was staged from
  the verified #184 source and the latest OTG recovery patch. Host
  reconstruction of the release initramfs matched the previous archive's
  regular file list. Only the two intended audio startup scripts changed.
- A reboot with the hub left connected, followed by a direct replug,
  reproduced the missing-notification case. Neither 0x53 nor 0x50 was
  logged, and no Type-C partner or USB bus was present. The speaker card
  registered normally. A one-shot live probe read CID 1 and received an
  acknowledgement for AP OTG enable. Event 0x50 followed about 266 ms
  later, with confirmed power and user-confirmed keyboard and mouse input.
  The next candidate also schedules up to three reads from the first
  disconnected UCSI status at service startup, two seconds apart, to
  cover a hub already present without a CID event.
- With that startup candidate active, the owner left the hub connected
  throughout a normal restart and confirmed keyboard and mouse input
  without replugging. The kernel read CID 1 at about 7.71 s, received
  event 0x50 at about 7.98 s, and received power approval at 8.00 s.
  The tested installation still used the temporary module and audio
  overrides.
  After switching to a PC cable, the same kernel completed a 12.2-second
  s2idle cycle. The owner verified touch and audio, while the USB gadget
  returned to configured state and Windows enumerated COM20.
- The isolated release candidate kernel and modules compiled from the
  verified #184 source with the startup OTG patch. The wrapped ARM64
  payload matched the rebuilt Image, and the embedded archive matched
  the reconstructed initramfs. The candidate module matched the file
  inside the updated module archive, and all five local candidate files
  passed readback checksums. The separate NativeArmadaFix entry remains
  to be booted with the release module and without temporary overrides.
- The owner approved staging the candidate on the dedicated Armada EFI
  and root partitions. The EFI inventory contained only the prior release
  files, all retained. The two new EFI files passed readback verification.
  The root filesystem now contains the candidate UCSI module in the
  standard module location with the original loader restored. The GLINK
  and audio test overrides were disabled. A copy of the pre-test module
  and loader configuration is in the private root rollback directory.
- Independent candidate device test: NativeArmadaFix loaded the expected
  regular UCSI module, brought up the preconnected hub through a CID
  redetect near eight seconds, and registered its speaker card with the
  embedded startup configuration. The owner confirmed input and audio.
- Resume regression: with the PC cable attached and KScreen reporting
  144 Hz, a roughly 25-second s2idle cycle returned to full-screen visual
  corruption. Wi-Fi SSH, the sound card, and COM20 were available after
  resume. The hub and its HID devices enumerated when reconnected. A
  Wayland DPMS off/on cycle restored the picture, confirmed by the owner.
- Refresh-rate control: on the same boot and PC connection, KScreen was
  switched from 144 Hz to 120 Hz. After 32.7 seconds in s2idle, the owner
  confirmed a normal image. The sound card and COM20 were available.
- Return to 144 Hz: on the same boot with the PC cable attached, the
  owner confirmed a normal image after another s2idle cycle. KScreen
  reported 144 Hz after resume, the built-in sound card was still
  registered, and Windows reported COM20 present. Both a corrupted and
  a normal wake have now been observed at 144 Hz. One cycle at 120 Hz
  passed. The display failure remains intermittent and its dependence
  on refresh rate has not been established. The owner deferred display
  investigation while integrating the USB and speaker fixes.
- The two UCSI files from the tested build match the files in
  [kernel commit 30fc5c7](https://github.com/Axiang-dev/oppo-pad-mini-linux-kernel/commit/30fc5c7eaa16e29d24a9793c067c177f6d72bb9e).
  The [Actions build](https://github.com/Axiang-dev/oppo-pad-mini-linux-kernel/actions/runs/51059710376)
  checks this kernel source. The release package still requires matching
  kernel modules and an early boot image that includes the speaker fix.
- Bluetooth check on the USB/audio test installation: the address
  service succeeded, the three QCA firmware files were present in the
  mounted root, and rfkill reported no block. The kernel logged an
  early missing firmware file and then successful QCA UART setup.
  BlueZ continued to report `Powered: no` and `PowerState: off-enabling`.
- Live Bluetooth fix: the startup address service exited around 6.39 s,
  before QCA setup finished around 7.79 s. Afterward, the management
  interface found an unconfigured UART controller missing its public
  address. The helper now requires a readback of this tablet's expected
  address before returning success. On the existing boot, the updated
  helper set the address and BlueZ reported the controller powered on.
  The owner paired a Bluetooth gamepad and confirmed working buttons.
  The new helper is installed on that tablet and staged by both rootfs
  build paths.
- Restart with the corrected helper and built-in UART driver: the address
  service timed out at about 51.53 s, and the first successful UART
  firmware setup then occurred at about 52.88 s. BlueZ still reported
  the controller off. Address verification fixes the live path but the
  boot sequence also needs to change. The next candidate makes the
  UART driver modular and loads it from the address service after the
  Armada root and firmware are available. The separate NativeArmadaBt
  candidate built successfully with the same initramfs and radio DTB.
  Its EFI pair and module archive passed checksum and module dependency
  checks. The owner approved deployment. The two new files were added to
  `armada-esp` and passed readback. The trial service loads its modules
  from an isolated directory on Armada root when the QCA UART driver
  is absent. The existing NativeArmadaFix and NativeArmadaLocal loaders
  and their images passed the original checksums after installation.
- The owner booted NativeArmadaBt and confirmed that the Bluetooth
  mouse was usable immediately after startup without manually toggling
  Bluetooth. The running system loaded hci_uart, btqca and btbcm from the
  modular build. QCA UART setup succeeded and the installed address was
  verified at approximately 10.56 s. BlueZ reported the controller
  powered on. No early missing QCA firmware message or BlueZ Invalid
  Index error was found in that boot's filtered logs. The speaker card
  was present and Wi-Fi SSH reconnected.
- The tested modular UART configuration is in
  [kernel commit a47efd7](https://github.com/Axiang-dev/oppo-pad-mini-linux-kernel/commit/a47efd786f2fca32eeb7771b43ba9ebce229bb90).
  It retains the validated USB commit and checks the three Bluetooth
  modules during the ARM64 compile. The published Preview 1 assets
  still point to the previous build.
- Diagnostic rollback record: restore the saved original loader at
  `/var/lib/opd2515/usb-otg/opd2515-usb-otg-load.original` to
  `/etc/modprobe.d/opd2515-usb-otg-load` with its original mode and
  ownership. Remove the one temporary GLINK configuration at
  `/etc/modprobe.d/90-opd2515-glink-diagnostic.conf`. Reboot and compare
  both active module build IDs against the original release modules.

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

## NativeTest188 storage and Alien Swarm

Online resize2fs grew ext4 from 32 GiB to 36,490,235 blocks of 4096 bytes
on the existing sda17. The ext4 error count was zero afterwards.
With ARM Proton 11.0 and the host devel Turnip ICD exposed via /run/host,
DXVK selected Adreno 829 at 1280x720. GPU execution advanced by 13.06 s
and the tester confirmed movement and firing in a mission. This was a manual
deployment. The automated service staging and game scope have separate
fixture tests in tests/test-device-services.sh and tests/test-grow-armada.py.

## ARM Proton default ICD selection

On NativeTest188 the helper migrated the unchanged trial configuration.
Inside SteamLinuxRuntime_4-arm64, importing the generated settings with a
synthetic non-630 SteamAppId and a simulated Proton session, then running
vulkaninfo with the resulting environment, reported Adreno (TM) 829 and
turnip Mesa driver. This checks driver discovery only, not another game's FPS.

## Steam desktop setup on NativeTest188

Both URLs returned reason 5 with stage one complete and stage two incomplete.
Steam's own completion method changed both reasons to 0. The tester confirmed
access. The staged helper returned complete on the repaired desktop.
The mock tests cover lock exclusions and module changes. Automatic triggering
on a newly installed image still needs device testing.
