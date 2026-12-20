#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
set -euo pipefail

if [[ $# != 4 && $# != 5 ]]; then
    printf 'Usage: %s STAGED_ROOT VERIFIED_BOOT ROOT_UUID NEW_OUTPUT [EFI_ENTRY]\n' "$0" >&2
    exit 2
fi
root=$(realpath -e -- "$1")
boot=$(realpath -e -- "$2")
uuid=$3
output=$(realpath -m -- "$4")
entry=${5:-NativeGh184}
[[ "$entry" =~ ^Native[A-Za-z0-9]{1,32}$ ]]
boot_files=("$entry.efi" "$entry.img")
if [[ "$entry" != NativeGh184 ]]; then boot_files+=(NativeMulti.dtb); fi
if [[ "$entry" == NativeArmadaRadio || "$entry" == NativeArmadaLocal ]]; then
    boot_files+=(NativeRadio.dtb Radio-qupv3fw.elf Radio-ornbcscal10.b11
        Radio-ornbcscal10.bin Radio-ornbtfw10.tlv Radio-ornnv10.bin)
fi
config_binding=0
case "$entry" in
    NativeArmadaCfg|NativeArmadaFw|NativeArmadaRadio|NativeArmadaLocal) config_binding=1 ;;
esac
test "$(id -u)" -eq 0
test "$root" != /
[[ "$output" != "$root" && "$output" != "$root/"* && "$root" != "$output/"* ]]
[[ "$uuid" =~ ^[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}$ ]]
boot_script=$(cpio -i --quiet --to-stdout -F "$boot/inputs/rebuilt-autonomous.cpio" bin/boot-armada)
if [[ "$config_binding" == 1 ]]; then
    grep -Fxq 'armada_uuid=' <<<"$boot_script"
    grep -Fxq 'armada_partuuid=' <<<"$boot_script"
    partuuid=$(<"$boot/result/armada-root-partuuid")
else
    grep -Fxq "armada_uuid=$uuid" <<<"$boot_script"
    partuuid=$(sed -n 's/^armada_partuuid=//p' <<<"$boot_script")
fi
if [[ "$entry" != NativeGh184 ]]; then
    [[ "$partuuid" =~ ^[a-f0-9]{8}(-[a-f0-9]{4}){3}-[a-f0-9]{12}$ ]]
fi
(
    cd "$boot/result"
    sha256sum --strict -c SHA256SUMS
)
grep -qx 'ID=armada' "$root/usr/lib/os-release"
test -s "$root/usr/lib/firmware/qcom/opd2515/adsp.mdt"
if [[ "$entry" == NativeArmadaFw || "$entry" == NativeArmadaRadio || "$entry" == NativeArmadaLocal ]]; then
    (cd "$root/var/lib/opd2515/early-firmware"; sha256sum --strict -c SHA256SUMS)
fi
if [[ "$entry" == NativeArmadaLocal ]]; then
    grep -qx 1 "$boot/result/speaker-calibration-runtime"
    (cd "$root/var/lib/opd2515/speaker-calibration"; sha256sum --strict -c SHA256SUMS)
fi
test -s "$root/var/home/armada/.local/lib/opd2515/qt6/plugins/ksystemstats/ksystemstats_plugin_gpu.so"
systemctl --root="$root" is-enabled var-lib-opd2515-swap-swapfile.swap opd2515-bluetooth-address.service

mkdir -m 0700 -- "$output"
for file in "${boot_files[@]}"; do
    install -m 0600 "$boot/result/$file" "$output/"
done
if [[ "$entry" != NativeGh184 ]]; then
    install -m 0600 /dev/null "$output/armada-root-partuuid"
    printf '%s\n' "$partuuid" > "$output/armada-root-partuuid"
    boot_files+=(armada-root-partuuid)
fi
image="$output/armada-root.ext4"
install -m 0600 /dev/null "$image"
truncate -s 32G "$image"
mke2fs -q -t ext4 -L armada-root -U "$uuid" -m 1 -d "$root" "$image"
e2fsck -fn "$image" | tee "$output/e2fsck.txt"
test "$(blkid -p -s UUID -o value "$image")" = "$uuid"
test "$(blkid -p -s LABEL -o value "$image")" = armada-root
if [[ "$config_binding" == 1 ]]; then
    here=$(cd -- "$(dirname -- "$0")" && pwd)
    python3 "$here/early-boot/efi/write-armada-root-config.py" \
        "$image" "$output/armada-root-partuuid" "$output/ArmadaRoot.cfg"
    boot_files+=(ArmadaRoot.cfg)
fi
(
    cd "$output"
    sha256sum "${boot_files[@]}" armada-root.ext4 > SHA256SUMS.tmp
    mv -- SHA256SUMS.tmp SHA256SUMS
)
printf 'OPD2515 package verified at %s\n' "$output"
