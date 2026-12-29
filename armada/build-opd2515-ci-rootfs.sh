#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
set -euo pipefail
umask 077

if [[ $# != 1 && $# != 2 ]]; then
    printf 'Usage: %s NEW_OUTPUT_DIRECTORY [VERIFIED_BOOT_ARTIFACT]\n' "$0" >&2
    exit 2
fi

repo=$(cd -- "$(dirname -- "$0")/.." && pwd)
[[ ! -e "$1" && ! -L "$1" ]]
output=$(realpath -m -- "$1")
test "$(id -u)" -eq 0
scratch=$(mktemp -d -- "$(dirname -- "$output")/.opd2515-rootfs.XXXXXXXX")
trap 'rm -rf -- "$scratch"' EXIT
printf 'Workspace filesystem\n'
df -h "$scratch"

if [[ $# == 2 ]]; then
    assets=$(realpath -e -- "$2")
    cmp "$assets/opd2515-build.lock.json" "$repo/armada/opd2515-build.lock.json"
    python3 "$repo/scripts/fetch-opd2515-release-assets.py" "$assets" --verify-only
else
    assets="$scratch/assets"
    python3 "$repo/scripts/fetch-opd2515-release-assets.py" "$assets"
fi

# Reject a stale release addon before fetching or unpacking the desktop.
release=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["kernel"]["release"])' \
    "$repo/armada/opd2515-build.lock.json")
if ! tar -tJf "$assets/opd2515-system-addon.tar.xz" "usr/lib/modules/$release/modules.dep" >/dev/null; then
    printf 'Missing boot assets for %s. Build and pin the matching boot artifact first.\n' "$release" >&2
    exit 1
fi

time bash "$repo/armada/fetch-opd2515-oci.sh" "$scratch/oci"
time python3 "$repo/armada/unpack-rootfs.py" "$scratch/oci" "$scratch/oci/config.json" "$scratch/armada"
rm -rf -- "$scratch/oci"
root="$scratch/armada/bundle/rootfs"
time bash "$repo/armada/stage-opd2515-prebuilt-rootfs.sh" "$root" "$assets" "$scratch/rpms"

for path in \
    etc/opd2515/bluetooth-address \
    var/lib/opd2515/early-firmware \
    var/lib/opd2515/speaker-calibration \
    usr/lib/firmware/qcom/opd2515 \
    usr/lib/firmware/vnd_tp_fw_main.bin; do
    if [[ -e "$root/$path" || -L "$root/$path" ]]; then
        printf 'Unexpected device-specific input: %s\n' "$path" >&2
        exit 1
    fi
done

# The matching NativeArmadaLocal.img supplies the speaker service at boot.
for path in \
    "usr/lib/modules/$release/modules.dep" \
    etc/systemd/system/var-lib-opd2515-swap-swapfile.swap \
    etc/systemd/system/opd2515-bluetooth-address.service; do
    if [[ ! -s "$root/$path" ]]; then
        printf 'Missing rootfs component: %s\n' "$path" >&2
        exit 1
    fi
done

for unit in opd2515-swapfile.service var-lib-opd2515-swap-swapfile.swap; do
    cmp "$repo/armada/device-config/$unit" "$root/etc/systemd/system/$unit"
done
systemctl --root="$root" is-enabled --quiet var-lib-opd2515-swap-swapfile.swap
bash "$repo/armada/check-opd2515-modules.sh" "$root" "$release"
cmp "$repo/armada/device-config/opd2515-bluetooth-address.service" \
    "$root/etc/systemd/system/opd2515-bluetooth-address.service"

cmp "$repo/armada/device-config/oppo-pad-mini.conf" \
    "$root/usr/lib/armada/devices/oppo-pad-mini.conf"
test -x "$root/usr/libexec/armada/device-env"
test -x "$root/usr/bin/ldconfig"
cmp <(printf '%s\n' '/run/opd2515-armada/mesa-cache') "$root/etc/ld.so.conf.d/00-opd2515-mesa.conf"
cmp "$repo/armada/device-config/opd2515-gamescope-session" "$root/etc/gamescope-session-plus/sessions.d/steam"
cmp "$repo/armada/device-config/opd2515-gamescope" "$root/usr/libexec/armada/opd2515-gamescope"
test -x "$root/usr/libexec/armada/opd2515-gamescope"

stage="$scratch/output"
mkdir -m 0700 -- "$stage"
image="$scratch/armada-root.ext4"
truncate -s 32G "$image"
df -h "$scratch"
time mke2fs -q -t ext4 -L armada-root -m 1 -d "$root" "$image"
rm -rf -- "$scratch/armada"
e2fsck -fn "$image" | tee "$stage/e2fsck.txt"
test "$(blkid -p -s TYPE -o value "$image")" = ext4
test "$(blkid -p -s LABEL -o value "$image")" = armada-root
uuid=$(blkid -p -s UUID -o value "$image")
[[ "$uuid" =~ ^[a-f0-9]{8}(-[a-f0-9]{4}){3}-[a-f0-9]{12}$ && "$uuid" != 00000000-0000-0000-0000-000000000000 ]]
bytes=$(stat -c '%s' "$image")
test "$bytes" = 34359738368
sha256sum "$image" | sed 's/  .*$/  armada-root.ext4/' > "$stage/armada-root.ext4.sha256"

# Keep each file below GitHub's Release asset limit. The joined gzip stream
# is compatible with the ColorOS installer.
time pigz -1 -n -c -- "$image" | split -b 1900M -d -a 2 - "$stage/armada-root.ext4.gz.part-"
(
    cd "$stage"
    parts=(armada-root.ext4.gz.part-*)
    sha256sum -- "${parts[@]}" > SHA256SUMS
    cat -- "${parts[@]}" | sha256sum | sed 's/  -$/  armada-root.ext4.gz/' > armada-root.ext4.gz.sha256
    cat -- "${parts[@]}" | pigz -dc | sha256sum | sed 's/  -$/  armada-root.ext4/' | cmp armada-root.ext4.sha256 -
    {
        printf '# OPD2515 ArmadaOS rootfs build\n\n'
        printf "Build commit \`%s\`\n\n" "${GITHUB_SHA:-local}"
        printf "Filesystem \`ext4\` with label \`armada-root\`\n\n"
        printf "Filesystem UUID \`%s\` and logical size \`%s\` bytes\n\n" "$uuid" "$bytes"
        printf "Kernel \`%s\`\n\n" "$release"
        printf 'The filesystem check and decompressed image checksum passed.\n\n'
        printf '| Attachment | Bytes | SHA-256 |\n| --- | ---: | --- |\n'
        while read -r digest name; do
            printf "| \`%s\` | %s | \`%s\` |\n" "$name" "$(stat -c '%s' "$name")" "$digest"
        done < SHA256SUMS
        printf '\n```text\n'
        cat armada-root.ext4.sha256 armada-root.ext4.gz.sha256
        printf '```\n'
    } > BUILD-SUMMARY.md
)
cp -- "$repo/armada/"{opd2515-build.lock.json,opd2515-release-assets.json} "$stage/"
mv -T -- "$stage" "$output"
printf 'OPD2515_ROOTFS_OUTPUT=%s\n' "$output"
