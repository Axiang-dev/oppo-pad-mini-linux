# Armada OS integration

On one OPD2515, `NativeGh184.efi` booted the GitHub-source #184 kernel into
Plasma using the tablet's existing Armada OS root filesystem. The desktop,
touchscreen, internal speaker playback, Wi-Fi, and Adreno 829 were verified.
The same boot also passed a follow-up check with a USB hub keyboard, a 2.4 GHz
controller, and English/Pinyin switching on the physical keyboard. The existing
root filesystem supplied the active OTG module and input packages in that test.

The [rebuild baseline](OPD2515-BASELINE.md) records the pinned OCI base and
kernel, the available staging commands, and the components supplied by the
installed system. Completing the Armada OS image requires packaging the EFI
and early-boot environment, assembling the remaining userspace overlays and
firmware inputs, and testing a fresh installation and recovery.

The [Chinese deployment checklist](../docs/armada-deployment-checklist.zh-CN.md)
lists the system components, device-specific inputs, and outstanding release
acceptance tests.
