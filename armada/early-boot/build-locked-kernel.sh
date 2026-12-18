#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
set -euo pipefail
umask 077

if [[ $# != 7 ]]; then
    printf 'Usage: %s KERNEL_ARCHIVE STOCK_INPUTS RUNTIME EDK2_INCLUDE NATIVE_MULTI_DTB ROOT_UUID NEW_BOOT\n' "$0" >&2
    exit 2
fi

archive=$(realpath -e -- "$1")
stock=$(realpath -e -- "$2")
runtime=$(realpath -e -- "$3")
edk2=$(realpath -e -- "$4")
template=$(realpath -e -- "$5")
uuid=$6
boot=$(realpath -m -- "$7")
here=$(cd -- "$(dirname -- "$0")" && pwd)
test "$(id -u)" -eq 0
[[ "$uuid" =~ ^[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}$ ]]
test ! -e "$boot"
test -f "$edk2/Uefi.h"
test -s "$stock/armada-root-partuuid"
printf '%s  %s\n' 3cf1c3c07b663f66a08e5596bbc9c82224fa55bca9e0b051cb70507d4090b037 "$template" | sha256sum -c -
mapfile -t pin < <(python3 -c 'import json,sys; k=json.load(open(sys.argv[1]))["kernel"]; print(k["tree"], k["release"], k["build"], sep="\n")' "$here/../opd2515-build.lock.json")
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

tar -xzf "$archive" --strip-components=1 --no-same-owner --no-same-permissions -C "$src"
test ! -e "$src/.git"
git -C "$src" init -q --object-format=sha1
git -C "$src" -c core.autocrlf=false -c core.filemode=true add -f -- .
test "$(git -C "$src" write-tree)" = "${pin[0]}"
printf 'Verified the pinned Linux source tree\n'

python3 "$here/build-speaker-headers.py" "$stock/speaker/acdb_cal.acdb" "$local_inputs/speaker"
for name in ornbcscal10.b11 ornbcscal10.bin ornbtfw10.tlv ornnv10.bin; do
    install -m 0644 "$stock/qca/$name" "$firmware/qca/"
done
install -m 0644 "$stock/qcom/opd2515/qupv3fw.elf" "$firmware/qcom/opd2515/"
(
    cd "$local_inputs"
    sha256sum firmware/qca/* firmware/qcom/opd2515/qupv3fw.elf > SHA256SUMS
)

dtc -q -I dts -O dtb -o "$out/$dtb" "$src/tools/opd2515/verified-board.dts"
cp "$src/arch/arm64/configs/opd2515_defconfig" "$out/.config"
config=("$src/scripts/config" --file "$out/.config")
make_out=(make -C "$src" O="$out")
"${config[@]}" --set-str INITRAMFS_SOURCE "" --set-str EXTRA_FIRMWARE_DIR "$firmware"
"${make_out[@]}" olddefconfig
"${make_out[@]}" -o "$dtb" -j"$jobs" Image modules
test "$(cat "$out/include/config/kernel.release")" = "${pin[1]}"
"${make_out[@]}" INSTALL_MOD_PATH="$modules" INSTALL_MOD_STRIP=1 modules_install

cp -a "$src/drivers/staging/opd2515/." "$ext/"
install -m 0644 "$local_inputs/speaker/apm-stock-speaker-graph.h" "$ext/speaker-apm/stock-speaker-graph.h"
install -m 0644 "$local_inputs/speaker/amdb-stock-speaker-graph.h" "$ext/speaker-amdb/stock-speaker-graph.h"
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

python3 "$here/build-initramfs.py" --modules "$modules/lib/modules/${pin[1]}/kernel" \
    --overrides "$overrides" --runtime "$runtime" --stock "$stock" --root-uuid "$uuid" --output "$ramdisk"
"${config[@]}" --set-str INITRAMFS_SOURCE "$ramdisk"
"${make_out[@]}" olddefconfig
"${make_out[@]}" -o "$dtb" -j"$jobs" Image
gzip -dc "$out/usr/initramfs_inc_data" | cmp - "$ramdisk"
package="$boot/package"
python3 "$here/efi/build-boot-pair.py" "$out/arch/arm64/boot/Image" "$edk2" "$package"
install -m 0600 "$template" "$package/NativeMulti.dtb"
tar -C "$modules" --exclude='lib/modules/*/build' -cf - lib/modules | xz -T4 -3 > "$package/kernel-modules.tar.xz"
(
    cd "$package"
    sha256sum NativeGh184Runtime.efi NativeGh184Runtime.img NativeMulti.dtb kernel-modules.tar.xz > SHA256SUMS
    sha256sum --strict -c SHA256SUMS
)
mv -T -- "$package" "$boot/result"
