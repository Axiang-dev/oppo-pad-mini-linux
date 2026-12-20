#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
set -euo pipefail
umask 077

if [[ $# != 5 && $# != 6 ]]; then
    printf 'Usage: %s RELEASE_ASSETS OCI_CACHE LOCAL_DEVICE_INPUTS NEW_WORK NEW_INSTALL_PACKAGE [VERIFIED_RPM_CACHE]\n' "$0" >&2
    exit 2
fi
repo=$(cd -- "$(dirname -- "$0")/.." && pwd)
assets=$(realpath -e -- "$1")
cache=$(realpath -e -- "$2")
device=$(realpath -e -- "$3")
work=$(realpath -m -- "$4")
package=$(realpath -m -- "$5")
test "$(id -u)" -eq 0
test ! -e "$package"
test ! -e "$work"
[[ "$package" != "$work" && "$package" != "$work/"* && "$work" != "$package/"* ]]
for command in python3 umoci tar mke2fs e2fsck blkid; do
    command -v "$command" >/dev/null
done
python3 "$repo/scripts/fetch-opd2515-release-assets.py" "$assets" --verify-only
(cd "$device"; sha256sum --strict -c SHA256SUMS)
uuid=$(<"$device/root-filesystem-uuid")
[[ "$uuid" =~ ^[a-f0-9]{8}(-[a-f0-9]{4}){3}-[a-f0-9]{12}$ && "$uuid" != 00000000-0000-0000-0000-000000000000 ]]
mkdir -m 0700 -- "$work"
rpm_manifest="$repo/armada/device-config/input/fcitx-rpms.SHA256SUMS"
if [[ $# == 6 ]]; then
    rpm_cache=$(realpath -e -- "$6")
else
    rpm_cache="$work/fcitx-rpms"
    python3 "$repo/armada/fetch-fedora-rpms.py" "$rpm_manifest" "$rpm_cache"
fi
(cd "$rpm_cache"; sha256sum --strict -c "$rpm_manifest")

python3 "$repo/armada/unpack-rootfs.py" "$cache" "$cache/config.json" "$work/armada"
root="$work/armada/bundle/rootfs"
tar -xJf "$assets/opd2515-system-addon.tar.xz" -C "$root" --numeric-owner --same-permissions
tar -xJf "$device/opd2515-device-addon.tar.xz" -C "$root" --numeric-owner --same-permissions
rpm_target="$root/var/lib/opd2515/fcitx-rpms"
while read -r digest filename; do
    name=${filename#./}
    [[ "$digest" =~ ^[a-f0-9]{64}$ && "$name" =~ ^[A-Za-z0-9.+_-]+\.rpm$ ]]
    install -m 0644 -- "$rpm_cache/$name" "$rpm_target/"
done < "$rpm_manifest"
(cd "$rpm_target"; sha256sum --strict -c SHA256SUMS)
for directory in early-firmware speaker-calibration; do
    (cd "$root/var/lib/opd2515/$directory"; sha256sum --strict -c SHA256SUMS)
done
cmp "$device/bluetooth-address" "$root/etc/opd2515/bluetooth-address"
test -s "$root/usr/lib/firmware/qcom/opd2515/adsp.mdt"
test -s "$root/var/home/armada/.local/lib/opd2515/qt6/plugins/ksystemstats/ksystemstats_plugin_gpu.so"

mkdir -m 0700 -- "$package"
install -m 0600 -- "$assets/"{NativeArmadaLocal.efi,NativeArmadaLocal.img,NativeMulti.dtb,NativeRadio.dtb} "$package/"
install -m 0600 -- "$device/boot/"{Radio-qupv3fw.elf,Radio-ornbcscal10.b11,Radio-ornbcscal10.bin,Radio-ornbtfw10.tlv,Radio-ornnv10.bin} "$package/"
install -m 0600 -- "$device/"{armada-root-partuuid,bluetooth-address} "$package/"
image="$package/armada-root.ext4"
truncate -s 32G "$image"
mke2fs -q -t ext4 -L armada-root -U "$uuid" -m 1 -d "$root" "$image"
e2fsck -fn "$image"
test "$(blkid -p -s UUID -o value "$image")" = "$uuid"
python3 "$repo/armada/early-boot/efi/write-armada-root-config.py" \
    "$image" "$package/armada-root-partuuid" "$package/ArmadaRoot.cfg"
(
    cd "$package"
    sha256sum Native* Radio-* ArmadaRoot.cfg armada-root-partuuid armada-root.ext4 > SHA256SUMS
    gzip -1 -n -c armada-root.ext4 > armada-root.ext4.gz.tmp
    mv -- armada-root.ext4.gz.tmp armada-root.ext4.gz
    sha256sum armada-root.ext4.gz > armada-root.ext4.gz.sha256
)
printf 'OPD2515_INSTALL_PACKAGE=%s\n' "$package"
