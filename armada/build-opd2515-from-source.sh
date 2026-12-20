#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
set -euo pipefail
umask 077

if [[ $# != 10 && $# != 11 ]]; then
    printf 'Usage: %s ADB_SERIAL OCI_CACHE RAW_CONFIG KERNEL_ARCHIVE EDK2_INCLUDE NATIVE_MULTI_DTB RPM_CACHE MONITOR_ASSETS NEW_WORK NEW_OUTPUT [PREBUILT_BASE_DIRECTORY]\n' "$0" >&2
    exit 2
fi

serial=$1
base=${11:-}
if [[ -n "$base" ]]; then
    base=$(realpath -e -- "$base")
elif [[ "$2" == - && "$3" == - ]]; then
    command -v skopeo >/dev/null
    download_oci=1
else
    cache=$(realpath -e -- "$2")
    config=$(realpath -e -- "$3")
fi
archive=$4
edk2=$5
template=$6
if [[ "$archive" != - ]]; then archive=$(realpath -e -- "$archive"); fi
if [[ "$edk2" != - ]]; then edk2=$(realpath -e -- "$edk2"); fi
if [[ "$template" != - ]]; then template=$(realpath -e -- "$template"); fi
if [[ -z "$base" ]]; then
    rpms=$7
    monitor=$8
    if [[ "$rpms" != - ]]; then rpms=$(realpath -e -- "$rpms"); fi
    if [[ "$monitor" != - ]]; then monitor=$(realpath -e -- "$monitor"); fi
fi
work=$(realpath -m -- "$9")
output=$(realpath -m -- "${10}")
here=$(cd -- "$(dirname -- "$0")" && pwd)
test "$(id -u)" -eq 0
test ! -e "$work"
test ! -e "$output"
[[ "$work" != "$output" && "$work" != "$output/"* && "$output" != "$work/"* ]]
for tool in python3 git cpio dtc depmod modinfo systemctl readelf mke2fs e2fsck blkid clang lld-link; do
    command -v "$tool" >/dev/null
done
mkdir -m 0700 -- "$work"
stock="$work/device-inputs"
boot="$work/boot"
runtime="$work/runtime"
uuid=$(cat /proc/sys/kernel/random/uuid)
entry_suffix=${uuid//-/}
entry="NativeArmada${entry_suffix:0:12}"
if [[ "${OPD2515_EFI_ROOT_CONFIG:-0}" == 1 ]]; then entry=NativeArmadaCfg; fi
if [[ "${OPD2515_EXTERNAL_EARLY_FIRMWARE:-0}" == 1 ]]; then entry=NativeArmadaFw; fi
if [[ "${OPD2515_EXTERNAL_RADIO:-0}" == 1 ]]; then entry=NativeArmadaRadio; fi
if [[ "${OPD2515_EXTERNAL_SPEAKER:-0}" == 1 ]]; then entry=NativeArmadaLocal; fi
collector=(--adb "${OPD2515_ADB:-adb}" --serial "$serial" --speaker-calibration --root-partition)
if [[ "$template" == - ]]; then
    collector+=(--efi-template)
    template="$stock/NativeMulti.dtb"
fi
python3 "$here/../scripts/collect-opd2515-coloros.py" "${collector[@]}" "$stock"

if [[ "$archive" == - ]]; then
    read -r repository commit < <(python3 -c 'import json,sys; k=json.load(open(sys.argv[1]))["kernel"]; print(k["repository"].removesuffix(".git"), k["commit"])' "$here/opd2515-build.lock.json")
    archive="$work/kernel-source.tar.gz"
    curl --fail --silent --show-error --location --retry 3 --connect-timeout 15 \
        --output "$archive.partial" "$repository/archive/$commit.tar.gz"
    mv -- "$archive.partial" "$archive"
fi
if [[ "$edk2" == - ]]; then
    edk2="$work/edk2-include"
    python3 "$here/early-boot/efi/fetch-edk2-headers.py" "$edk2"
fi

if [[ -n "$base" ]]; then
    (
        cd "$base"
        sha256sum --strict -c SHA256SUMS
        python3 -c 'import json,sys; base,current=[json.load(open(path)) for path in sys.argv[1:]]; sys.exit(0 if all(base[key]==current[key] for key in ("device","rootfs","kernel")) else "Base image build lock mismatch")' \
            opd2515-build.lock.json "$here/opd2515-build.lock.json"
    )
    image="$work/armada-base.ext4"
    zstd -dc "$base/armada-base.ext4.zst" | dd of="$image" bs=4M iflag=fullblock conv=sparse status=none
    test "$(blkid -p -s LABEL -o value "$image")" = armada-base
    e2fsck -fn "$image"
    root="$work/armada-base"
    mkdir "$root"
    mount -t ext4 -o loop "$image" "$root"
    trap 'umount "$root"' EXIT
else
    if [[ "${download_oci:-0}" == 1 ]]; then
        cache="$work/oci-download"
        bash "$here/fetch-opd2515-oci.sh" "$cache"
        config="$cache/config.json"
    fi
    python3 "$here/unpack-rootfs.py" "$cache" "$config" "$work/armada"
    root="$work/armada/bundle/rootfs"
fi
bash "$here/early-boot/build-runtime.sh" "$root" "$runtime"
bash "$here/early-boot/build-locked-kernel.sh" "$archive" "$stock" "$runtime" "$edk2" "$template" "$uuid" "$boot" "$entry"
if [[ -n "$base" ]]; then
    bash "$here/stage-opd2515-device.sh" "$root" "$boot" "$stock" "$stock/adsp" "$stock/bluetooth-address"
else
    bash "$here/stage-opd2515-rootfs.sh" "$root" "$boot" "$stock" "$stock/adsp" "$rpms" "$monitor" "$stock/bluetooth-address"
fi
bash "$here/pack-opd2515-rootfs.sh" "$root" "$boot" "$uuid" "$output" "$entry"
install -m 0600 "$stock/bluetooth-address" "$output/bluetooth-address"
gzip -1 -n -c "$output/armada-root.ext4" > "$output/armada-root.ext4.gz.tmp"
mv -- "$output/armada-root.ext4.gz.tmp" "$output/armada-root.ext4.gz"
(
    cd "$output"
    sha256sum armada-root.ext4.gz > armada-root.ext4.gz.sha256.tmp
    mv -- armada-root.ext4.gz.sha256.tmp armada-root.ext4.gz.sha256
)
printf 'Windows installation package prepared at %s\n' "$output"
