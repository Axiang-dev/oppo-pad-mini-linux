#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
set -euo pipefail
umask 077

if [[ $# != 7 && $# != 8 ]]; then
    printf 'Usage: %s KERNEL_SOURCE_OR_ARCHIVE STOCK_INPUTS RUNTIME EDK2_INCLUDE NATIVE_MULTI_DTB ROOT_UUID NEW_BOOT [EFI_ENTRY]\n' "$0" >&2
    exit 2
fi

kernel_source=$(realpath -e -- "$1")
stock=$2
runtime=$(realpath -e -- "$3")
edk2=$(realpath -e -- "$4")
template=$(realpath -e -- "$5")
uuid=$6
boot=$(realpath -m -- "$7")
entry=${8:-NativeGh184Runtime}
here=$(cd -- "$(dirname -- "$0")" && pwd)
test "$(id -u)" -eq 0
test ! -e "$boot"
test -f "$edk2/Uefi.h"
[[ "$entry" =~ ^Native[A-Za-z0-9]{1,32}$ && "$entry" != NativeGh184 ]]
stock_args=()
if [[ "$stock" == - ]]; then
    # Installation supplies the firmware and binds the public boot image to the root partition.
    [[ "$entry" == NativeArmadaLocal || "$entry" == NativeArmadaMaint ]]
    [[ "$uuid" == - ]]
else
    stock=$(realpath -e -- "$stock")
    test -s "$stock/armada-root-partuuid"
    [[ "$uuid" =~ ^[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}$ ]]
    stock_args=(--stock "$stock")
fi
external_radio=0
case "$entry" in
    NativeArmadaRadio|NativeArmadaLocal|NativeArmadaMaint) external_radio=1 ;;
esac
template_hash=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["boot"]["native_multi_dtb_sha256"])' "$here/../opd2515-build.lock.json")
printf '%s  %s\n' "$template_hash" "$template" | sha256sum -c -
mapfile -t pin < <(python3 -c 'import json,sys; k=json.load(open(sys.argv[1]))["kernel"]; print(k["tree"], k["release"], k["build"], k["commit"], sep="\n")' "$here/../opd2515-build.lock.json")
jobs=${JOBS:-$(nproc)}
export ARCH=arm64 CROSS_COMPILE=${CROSS_COMPILE:-aarch64-linux-gnu-} KBUILD_BUILD_VERSION=${pin[2]}
export KCONFIG_NOTIMESTAMP=1

mkdir -- "$boot"
src="$boot/linux"
out="$boot/out"
local_inputs="$boot/local-inputs"
modules="$boot/module-stage"
ext="$boot/external"
overrides="$boot/device-overrides"
dtb=arch/arm64/boot/dts/qcom/molokai-oppo-ivy.dtb
ramdisk="$boot/inputs/rebuilt-autonomous.cpio"
firmware="$local_inputs/firmware"
mkdir -p -- "$src" "$out/$(dirname "$dtb")" "$firmware/qca" "$firmware/qcom/opd2515" \
    "$ext" "$overrides" "$boot/inputs" "$modules"

if [[ -d "$kernel_source" ]]; then
    checkout=(git -c "safe.directory=$kernel_source" -C "$kernel_source")
    test "$("${checkout[@]}" rev-parse HEAD)" = "${pin[3]}"
    test "$("${checkout[@]}" rev-parse 'HEAD^{tree}')" = "${pin[0]}"
    "${checkout[@]}" archive HEAD | tar -x --no-same-owner --no-same-permissions -C "$src"
else
    tar -xzf "$kernel_source" --strip-components=1 --no-same-owner --no-same-permissions -C "$src"
fi
test ! -e "$src/.git"
git -C "$src" init -q --object-format=sha1
git -C "$src" -c core.autocrlf=false -c core.filemode=true add -f -- .
test "$(git -C "$src" write-tree)" = "${pin[0]}"
printf 'Verified the pinned Linux source tree\n'

if [[ "$stock" != - ]]; then
    for name in ornbcscal10.b11 ornbcscal10.bin ornbtfw10.tlv ornnv10.bin; do
        install -m 0644 "$stock/qca/$name" "$firmware/qca/"
    done
    install -m 0644 "$stock/qcom/opd2515/qupv3fw.elf" "$firmware/qcom/opd2515/"
    (
        cd "$local_inputs"
        sha256sum firmware/qca/* firmware/qcom/opd2515/qupv3fw.elf > SHA256SUMS
    )
fi

dtc -q -I dts -O dtb -o "$out/$dtb" "$src/tools/opd2515/verified-board.dts"
if [[ -f "$src/tools/opd2515/check-board.sh" ]]; then
    bash "$src/tools/opd2515/check-board.sh" "$out/$dtb"
fi
cp "$src/arch/arm64/configs/opd2515_defconfig" "$out/.config"
config=("$src/scripts/config" --file "$out/.config")
make_out=(make -C "$src" O="$out")
"${config[@]}" --set-str INITRAMFS_SOURCE "" --set-str EXTRA_FIRMWARE_DIR "$firmware"
if [[ "$external_radio" == 1 ]]; then
    command -v fdtput >/dev/null
    "${config[@]}" --set-str EXTRA_FIRMWARE "" --set-str EXTRA_FIRMWARE_DIR ""
fi
"${make_out[@]}" olddefconfig
# Kernels starting with the #190 candidate carry a resolved-config check.
# Older pinned sources retain their original build requirements.
if [[ -f "$src/tools/opd2515/check-armada-config.sh" ]]; then
    bash "$src/tools/opd2515/check-armada-config.sh" "$out/.config"
fi
grep -Fxq 'CONFIG_OPD2515_ICC_BOOT_QUIRKS=y' "$out/.config"
grep -Fxq '# CONFIG_OPD2515_VISUAL_ENTRY is not set' "$out/.config"
"${make_out[@]}" -o "$dtb" -j"$jobs" Image modules
test "$(cat "$out/include/config/kernel.release")" = "${pin[1]}"
# Restrict private inputs separately from the public kernel module tree.
(umask 022; "${make_out[@]}" INSTALL_MOD_PATH="$modules" INSTALL_MOD_STRIP=1 modules_install)

bash "$src/tools/opd2515/stage-external.sh" "$ext"
if [[ "$entry" == NativeArmadaLocal || "$entry" == NativeArmadaMaint ]]; then
    patch --batch --forward --fuzz=0 -d "$ext" -p1 < "$here/../../kernel/patches/opd2515-runtime-speaker-calibration.patch"
else
    python3 "$here/build-speaker-headers.py" "$stock/speaker/acdb_cal.acdb" "$local_inputs/speaker"
    install -m 0644 "$local_inputs/speaker/apm-stock-speaker-graph.h" "$ext/speaker-apm/stock-speaker-graph.h"
    install -m 0644 "$local_inputs/speaker/amdb-stock-speaker-graph.h" "$ext/speaker-amdb/stock-speaker-graph.h"
fi
"${make_out[@]}" M="$ext/wifi" CONFIG_ATH12K_AHB=y KCFLAGS=-DCONFIG_ATH12K_AHB=1 -j"$jobs" modules
for target in splash speaker-id speaker-card speaker-amdb speaker-apm speaker-fe speaker-lpass; do
    "${make_out[@]}" M="$ext/$target" -j"$jobs" modules
done
install -m 0644 "$ext/splash/opd2515_splashfb.ko" "$ext/speaker-id/opd2515-speaker-id.ko" "$overrides/"
install -m 0644 "$ext/speaker-card/opd2515-speaker-card-probe.ko" "$overrides/opd2515-speaker-continuous.ko"
install -m 0644 "$ext/speaker-amdb/opd2515-speaker-amdb.ko" "$ext/speaker-apm/snd-q6apm.ko" "$overrides/"
install -m 0644 "$ext/speaker-fe/q6apm-dai.ko" "$overrides/q6apm-dai-feedback.ko"
install -m 0644 "$ext/speaker-lpass/q6apm-lpass-dais.ko" "$overrides/q6apm-lpass-dais-feedback.ko"
install -m 0644 "$ext/wifi/ath12k.ko" "$ext/wifi/wifi7/ath12k_wifi7.ko" "$overrides/"
"${CROSS_COMPILE}strip" --strip-debug "$overrides/"*.ko
for module in "$overrides/"*.ko; do
    [[ "$(modinfo -F vermagic "$module")" == "${pin[1]} "* ]]
done

binding=(--root-uuid "$uuid")
case "$entry" in
    NativeArmadaCfg) binding=(--efi-root-config) ;;
    NativeArmadaFw|NativeArmadaRadio) binding=(--efi-root-config --external-firmware) ;;
    NativeArmadaLocal|NativeArmadaMaint) binding=(--efi-root-config --external-firmware --external-speaker-calibration) ;;
esac
python3 "$here/build-initramfs.py" --modules "$modules/lib/modules/${pin[1]}/kernel" \
    --overrides "$overrides" --runtime "$runtime" "${stock_args[@]}" "${binding[@]}" --output "$ramdisk"
"${config[@]}" --set-str INITRAMFS_SOURCE "$ramdisk"
"${make_out[@]}" olddefconfig
if [[ -f "$src/tools/opd2515/check-armada-config.sh" ]]; then
    bash "$src/tools/opd2515/check-armada-config.sh" "$out/.config"
fi
"${make_out[@]}" -o "$dtb" -j"$jobs" Image
gzip -dc "$out/usr/initramfs_inc_data" | cmp - "$ramdisk"
package="$boot/package"
efi_options=(--entry-name "$entry")
if [[ "$external_radio" == 1 ]]; then
    efi_options+=(--radio-dtb-template "$template")
fi
python3 "$here/efi/build-boot-pair.py" "$out/arch/arm64/boot/Image" "$edk2" "$package" "${efi_options[@]}"
install -m 0600 "$template" "$package/NativeMulti.dtb"
files=("$entry.efi" "$entry.img" NativeMulti.dtb kernel-modules.tar.xz)
if [[ "$external_radio" == 1 ]]; then
    files+=(NativeRadio.dtb)
fi
if [[ "$external_radio" == 1 && "$stock" != - ]]; then
    for src_file in "$firmware/qcom/opd2515/qupv3fw.elf" "$firmware/qca/"*; do
        name="Radio-${src_file##*/}"
        install -m 0600 "$src_file" "$package/$name"
        files+=("$name")
    done
fi
if [[ "$entry" == NativeArmadaLocal || "$entry" == NativeArmadaMaint ]]; then
    printf '%s\n' 1 > "$package/speaker-calibration-runtime"
    files+=(speaker-calibration-runtime)
fi
if [[ "$stock" != - && ( "$entry" == NativeArmadaCfg || "$entry" == NativeArmadaFw || "$external_radio" == 1 ) ]]; then
    install -m 0600 "$stock/armada-root-partuuid" "$package/"
    files+=(armada-root-partuuid)
fi
# Kbuild can copy private build-time modes into the public module indexes.
tar -C "$modules" --mode='u=rwX,go=rX' --exclude='lib/modules/*/build' -cf - "lib/modules/${pin[1]}" | xz -T4 -3 > "$package/kernel-modules.tar.xz"
(
    cd "$package"
    sha256sum "${files[@]}" > SHA256SUMS
    sha256sum --strict -c SHA256SUMS
)
mv -T -- "$package" "$boot/result"
