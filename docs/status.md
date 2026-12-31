# OPD2515 ArmadaOS status

[Rootfs Preview 2](https://github.com/Axiang-dev/oppo-pad-mini-linux/releases/tag/opd2515-rootfs-preview2) is the current public installation image for an OPD2515 with a prepared ColorOS dual-boot layout. [Installation guide](installation.md) · [Build inputs](../armada/opd2515-build.lock.json) · [Upstream alignment work on the development branch (Chinese)](opd2515-upstream-plan.zh-CN.md)

[Current test and next steps](opd2515-active.zh-CN.md) · [Verified results](opd2515-done.zh-CN.md) · [Outstanding tests and packaging](opd2515-pending.zh-CN.md)

The [assistant's optional first-boot files](experiments.md#assisted-first-boot-preferences) passed offline checks. Preview 2 retains its old /usr overlay. RPM persistence needs the later boot changes.

Development images now stage [a first-boot capacity setting and an on-demand USB login](experiments.md#storage-selection-and-usb-login). Both still need hardware testing.

[Native #203](opd2515-203.zh-CN.md) has a separate source build procedure. Both console modes passed offline packaging. The public installer and the default build lock remain unchanged.

The [Preview 2 assistant](agent-install.zh-CN.md) can now fetch and verify the matching Windows tools. [Mock checks](experiments.md#preview-2-assisted-install) passed. The new runner still needs a full installation on hardware.

[Turnip on #200](experiments.md#turnip-on-200-and-linux-74-conflict-rehearsal) used Devel for Alien Swarm and WinNative for WRC 9 in a temporary test. The installed helper now selects Devel by default after reboot.

## Native 202

On #202 the speaker card registered but graph 18 and 19 opens failed. After releasing audio clients and reinitializing the speaker service, PCM was running and the owner confirmed Firefox playback. Volume feedback is a separate check. A Wi-Fi retry had changed the shared firmware path. Preserve the speaker service's combined tree on retries. The causal link remains unverified.

Serial confirmed #202 and Plasma with Adreno 829 at 144 Hz. The initial ath12k insertion lacked qcom_serial_number. Restarting Wi-Fi after socinfo loaded restored connectivity. The early loader fix passed offline checks with both #200 and #202 drivers. Repack and verify a fresh boot before marking Wi-Fi fixed.

[Installation and readback](experiments.md#native-test-202) passed. The #201 handoff stalled and the old pair was retired. Boot and display results are tracked separately.

## Linux 7.4 trial

[Native #201](experiments.md#native-test-201) built and linked locally with the resolved board sources. [Installation and remounted readback](experiments.md#native-201-installation) passed. Boot acceptance is separate.

## USB keyboard on 200

The owner confirmed keyboard input. Firmware acknowledged host power
at 253.33 s. Linux enumerated the hub, keyboard and receiver using xHCI
and generic HID. A separate device on 1-1.3 failed its configuration
descriptor read with -32 before HID binding. Its identity remains unknown.
After unplug at 348.94 s firmware acknowledged power off at 348.97 s.
The host buses deregistered. Reconnecting the PC restored configured
device mode and the serial console. This covers one cycle only.

## Upstream alignment

**[Native #200](experiments.md#first-boot-of-200) reached a clear 144 Hz
desktop on the first restart from ColorOS.** The installed KWin retained
real-time scheduling, used Adreno 829 and accepted a client through
Xwayland. The system now indexes the matching Gallium before login.
The kernel carries the #199 panel delays and confines the tablet DPU
changes to the device again. All 1,790 files passed remounted readback.
The owner authorized removal of the old #198 pair after verification.
Cold start, wake artifacts and interaction still need device checks.
The public download and default build lock have not changed.

### Prior display controls

**[Native #198](experiments.md#native-test-198) reached KDE with visible
corruption on the original startup path.** #197 and #198 switched the
Adreno 829 Mesa workaround to a session lookup path. KWin's secure loader
ignored it and the compositor selected llvmpipe. Restoring the #195 DPU
and DSI files alone did not resolve the problem. The first temporary
mapping restored the picture but broke X11. It was discarded.

In a [second, RAM-only desktop test](experiments.md#native-198-desktop-control),
KWin rendered on Adreno 829 at 144 Hz with working Xwayland. The owner
confirmed a clean picture, three consecutive gesture checks, normal
operation after menu sleep, Clash and the preinstalled Steam menus.
The kernel recorded two suspend cycles with zero failures for one request.
The first cycle was short. CPU and GPU limits remained at Balanced.
Games and USB hub hotplug were deferred. A rare colored-noise event
after screen power cycling with Adreno active remains unexplained.

**NativeDesk198 has only been built and checked locally.** It packages
both session changes in a diagnostic initramfs using the #198 kernel
baseline. Cold boot, real-time scheduling impact, RPM upgrades and
Game Mode still need checks. The old NativeTest198 lost its session
changes on reboot.

**[Native #199](experiments.md#native-test-199) is offline only.** It
restores two panel initialization delays. The [kernel CI build](https://github.com/Axiang-dev/oppo-pad-mini-linux-kernel/actions/runs/52328493024)
passed. The [7.4 comparison](opd2515-kernel-delta.zh-CN.md) still has
five source conflicts with the full patch series. The #198 and #199 lab images include
diagnostic interrupts and an administrator console. #200 drops the probes
and keeps the lab console. The independent
EFI Stub remains untested. [Offline rehearsals](opd2515-offline-update.zh-CN.md)
covered #195 to #197, #197 to #198 and #198 to both #199 and #200. #196 is archived.

The `port/opd2515-armada-alignment` branch can pair its kernel, boot files, Windows Agent and rootfs in
[one manual Actions run](experiments.md#development-build-pairing).
Only local fixtures have exercised the pairing. Public downloads remain unchanged.

[Candidate #195](experiments.md#native-test-195) adds **Armada Performance**
to the desktop application menu and registers OPD2515 in SteamOS Manager.
The menu uses the existing Armada profiles and preserves a manual GPU clock
until the user selects automatic control. It is independent of the KDE
battery slider. The touch service now waits for the hardware and internal
display. Plasma remains the default. [On #195](experiments.md#native-test-195-desktop),
the owner confirmed touch in KDE. SteamOS Manager detected OPD2515.
Eco and Balanced matched kernel caps after explicit CLI selection.
TuneD set both CPU governors to schedutil at boot despite Armada's
Balanced selection. The graphical selector,
Performance under load and Gamescope session switching remain open.

The [#190 config audit](opd2515-kernel-config.zh-CN.md) identified missing
SquashFS Zstd support in #188. The [candidate checks](experiments.md#armada-kernel-configuration-audit)
cover GuestOS, FEX, input and firmware. The #189 wireless build passed.
[#191 and swap ordering](experiments.md#armada-desktop-kernel-and-swap-order)
address tracefs for SteamOS Manager, removable storage, memory pressure,
game scheduling, policy routing and the system swap unit. The
[#191 hardware test](experiments.md#native-test-191) reached KDE with
both GuestOS mounts and SteamOS Manager active. Touch, Bluetooth mouse,
speakers and the Steam store and community passed the first check. The
system build lock stays at #188. The lab menu now targets #198, the only Armada pair on this tablet.
[Direct boot](experiments.md#native-test-194) showed BFQ on all six UFS
logical disks. With simulated Proton settings in the ARM Steam runtime,
Vulkan detected Adreno 829 with Devel and WinNative. The tested Stable
library rejected this GPU. The helper now falls back to Devel for that
specific Stable build. [Alien Swarm on #194](experiments.md#native-test-194-alien-swarm)
used DXVK and Turnip Devel with advancing game GPU time. The owner
reported normal play. The [installed profile](experiments.md#native-test-194-installed-profile)
now identifies SM8845 and resolves the prime preset to cores 6 and 7.
All three desktop completion markers passed. The next login remains untested.
The [#193 boot](experiments.md#native-test-193) had active 8 GiB swap and no ordering cycle. [Candidate #193](experiments.md#combined-desktop-candidate-193)
includes the #192 RFCOMM change, ALSA and IIO dependencies, RNDIS host,
EROFS, Unicode and SMB support. The offline installer refreshes swap units
and excluded three built-in controller modules on #193. On #194 the two
local controller services were removed. Armada's standard HID preloads and
USB hotplug now handle controller driver loading. [One hub reconnect and
three controller modes](experiments.md#native-test-194-usb-hotplug) worked.
The controller port needed retries. [One desktop s2idle cycle](experiments.md#native-test-194-suspend)
restored the display, mouse, touch, audio, Wi-Fi and USB console.
Cold boot and suspend with a hub remain unverified. The next ramdisk
includes a [runtime directory fix](experiments.md#runtime-directory-handoff)
tested offline.
[Both kernel CI runs](experiments.md#github-build-results-for-192-and-193)
passed. The [local #193 boot package](experiments.md#local-193-test-package)
passed archive and dependency checks. The tablet reached KDE with zero failed
services. The owner confirmed touch, Bluetooth mouse input and speaker
playback. The [console shutdown change](experiments.md#diagnostic-console-stop)
is included in #194 and awaits a timed restart.

[Versioned test entries](experiments.md#versioned-radio-efi-entries)
now share the verified radio DTB format. The #188 packaging comparison passed.

The [Armada EFI lab](experiments.md#armada-efi-lab) stages an optional menu
for a pinned native test loader through #199. The [first manual boot](experiments.md#first-armada-menu-boot) reached KDE through #188. Direct EFI Stub boot remains untested. No change
to the installer, default boot path or published image.

The offline rootfs builders now add an exact OPD2515 model entry. After the isolated
trial, the installed #194 profile identified the tablet and SM8845. A fresh
image boot, migration of existing settings and power profiles under load
still need hardware checks. [Isolated test](experiments.md#opd2515-profile-in-an-isolated-root)

The [kernel inventory](opd2515-kernel-delta.zh-CN.md) covers all 116 paths between the Qualcomm base and #188. The [first five files](experiments.md#first-kernel-cleanup-on-the-alignment-branch) now match the Qualcomm baseline in the kernel work branch. Only affected objects were compiled. A [second cleanup](experiments.md#interconnect-trace-cleanup) removed the temporary ICC and RPMh screen messages. Seven paths in total now match the base. Cross-checking the other dependencies is still in progress.

The development profile now exposes BIG 0–7 and PRIME 6–7 to Armada.
[CPU preset tests](experiments.md#opd2515-cpu-presets) cover upstream selection
and Proton settings offline. Existing games explicitly set to prime may now
use only cores 6 and 7. Default game settings remain unrestricted by this change.

The [WCN7750 board check](experiments.md#wcn7750-board-supplies) now runs
in the boot workflow. The local test checks device tree connections only.
The [#189 wireless candidate](experiments.md#wcn7750-driver-candidate) changes
drivers on the kernel alignment branch. The system still pins #188. Firmware
collection and per-device Bluetooth address provisioning are unchanged.

## Preview 2 device results

On one OPD2515, installation verified the full 32 GiB root image before applying the per-device files. It then verified the firmware overlay and the EFI files. The owner confirmed the following at the desktop. [Installation and boot evidence](experiments.md#armadaos-installer-build-verification)

| Feature | Result on the installed image |
| --- | --- |
| KDE Plasma and touch | Reached the desktop and responded to touch input. |
| Internal speakers | Played audio through the tablet speakers. |
| Bluetooth | The owner's Bluetooth mouse worked. |
| USB host | A hub keyboard and mouse worked and resumed after the hub was unplugged and reconnected. |

## Maintenance candidate

Maintenance #188 targets Bluetooth loss during sleep. The owner confirmed mouse input after waking. Three s2idle cycles completed without the earlier IRQ shutdown. The diagnostic console needed manual recovery before the runtime change and returned automatically on the third wake. The rebuilt image also restored COM20 and Bluetooth mouse input after reboot and one sleep cycle. Public images keep this console disabled.

**Open wake issues on #188.** The screen briefly lit and went dark, requiring repeated power button presses. Desktop selection rectangles persisted with both mouse and touch until the Plasma shell was restarted. [Device observations](experiments.md#rebuilt-188-diagnostic-pair)
On #187 with the updated USB module, three hub connections worked while awake
and a test file under `/usr/bin` survived reboot. See the
[maintenance verification record](experiments.md#preview-2-maintenance-candidate)
for the host checks and pending device tests.

## Results from earlier installations

| Area | Device result |
| --- | --- |
| Dual boot | Unplugged cold boot and switching between ColorOS and ArmadaOS both worked with the matching root and EFI files. |
| Display and input | Brightness, volume and power-button locking worked. The owner used the touch keyboard and switched between English and Pinyin on a physical keyboard. |
| Networking and controllers | Wi-Fi, a 2.4 GHz XInput controller and a Bluetooth controller in PlayStation mode worked in earlier sessions. |
| System Monitor | KDE showed CPU, GPU, approximately 10.38 GiB of usable RAM and 8 GiB of swap. Dragging a window increased reported GPU activity. |
| Power and games | Basic charging and selected short suspend cycles worked. Earlier Steam sessions ran WRC 9 and Euro Truck Simulator 2. |

## Support limits

- The installer supports the prepared dual-boot layout. Initial partitioning, GBL installation and a ColorOS-free configuration are outside this installation guide.
- A wake can intermittently produce display corruption. Long battery suspend, default Vulkan behavior across games and SUPERVOOC remain outside the supported scope. [Roadmap](roadmap.md)
- The capacity tool passed host-side filesystem growth tests. The [capacity guide](storage.zh-CN.md) describes its current device scope.

Earlier release failures and experimental builds remain in the [experiment record](experiments.md). The [deployment checklist](armada-deployment-checklist.zh-CN.md) maps the device-specific files to their build and installation steps.

## Maintenance branch only

The first boot service grows a stock 32 GiB ext4 root within the existing
armada-root partition. See [storage](storage.zh-CN.md). The Turnip service
runs as armada at boot and on Steam library changes. It targets Proton 11.0
(ARM64) in the default library and preserves custom user_settings.py files.
[Turnip selection](gpu.md#maintenance-branch-arm-proton-defaults) follows
Armada's global and per-game settings, defaulting to Devel. Only Alien
Swarm (630) gets sysmem and 720p launch options.
For a late install, restart opd2515-turnip.service before relaunching the game.
Neither service has been verified on a fresh tablet installation.

### Steam desktop setup recovery

Test images watch Steam startup and registry changes as the armada user.
For the [Steam Deck desktop setup issue](https://github.com/ValveSoftware/steam-for-linux/issues/13910),
the helper asks the running client to finish stage two only when stage one
is complete and both Store and Community report setup lock code 5.
It skips parental, kiosk and Remote Play locks. It uses the existing local
Steam helper on loopback and python3-websocket-client. It does not enable
debugging or change the launcher. Client updates may change the internal
module IDs. Check `journalctl -u opd2515-steam-setup.service` if tabs stay grey.
