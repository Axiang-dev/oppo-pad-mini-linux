#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
# Complete the #203 native boot pair from the dedicated Linux 7.4 build.
set -euo pipefail
umask 022
console=0
flags=()
if [[ "${1-}" == --diagnostic-console ]]; then
    console=1
    flags+=(--diagnostic-console)
    shift
fi
if [[ $# != 6 || $EUID != 0 ]]; then
    echo 'Run as root: build-opd2515-203.sh [--diagnostic-console] TREE OUT RUNTIME EDK2 NATIVE_MULTI_DTB NEW_WORK' >&2
    exit 2
fi
repo=$(cd -- "$(dirname -- "$0")/.." && pwd)
system=39ea547ff1c5c1ee5a7c5688d2fb60d1b647413b
release=7.4.0-opd2515-74lab2
tree=$(realpath -e -- "$1")
out=$(realpath -e -- "$2")
runtime=$(realpath -e -- "$3")
edk2=$(realpath -e -- "$4")
template=$(realpath -e -- "$5")
work=$(realpath -m -- "$6")
[[ ! -L "$6" && ! -e "$work" && "$work" != *[[:space:]]* ]]
[[ $(realpath -e -- "$out/source") == "$tree" ]]
[[ $(cat "$out/include/config/kernel.release") == "$release" ]]
[[ $(git -C "$repo" rev-parse "$system^{tree}") == 6c1e207f2021a44b801ec7a351874001ab747666 ]]
artifacts="$out/artifacts"
(cd "$artifacts" && sha256sum -c SHA256SUMS)
cmp "$artifacts/kernel.config" "$out/.config"
printf '%s  %s\n' c8d3e61763e7d6fcedd9857f39e08d09abf7172673be96b4c73e8d5664729dd0 "$out/.config" \
    3cf1c3c07b663f66a08e5596bbc9c82224fa55bca9e0b051cb70507d4090b037 "$template" | sha256sum -c -
mkdir -m 0700 -- "$work"
sys="$work/system"
ext="$work/external"
modules="$work/modules"
overrides="$work/overrides"
ramdisk="$work/test203.cpio"
mkdir "$sys" "$modules" "$overrides"
git -C "$repo" archive "$system" | tar -xf - -C "$sys"
(cd "$edk2" && sha256sum -c "$sys/armada/early-boot/efi/edk2-headers.SHA256SUMS")
if [[ -f "$runtime/SHA256SUMS" ]]; then
    (cd "$runtime" && sha256sum -c SHA256SUMS)
fi
(cd "$runtime" && sha256sum OPD2515-Speaker-feedback.bin busybox fastrpc-arm64.tar.xz \
    gpu-reboot-guard hbp_input libgallium.xz return-bootloader) > "$work/runtime.sha256sums"

tar -xJf "$artifacts/kernel-modules.tar.xz" -C "$modules"
bash "$sys/tests/check-armada-desktop-modules.sh" "$modules" "$release"
export ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- KBUILD_BUILD_VERSION=203 LOCALVERSION=
export KBUILD_BUILD_USER=armada KBUILD_BUILD_HOST=opd2515
cd "$tree"
build=(make O="$out" -j"${JOBS:-4}")
bash tools/opd2515/stage-external.sh "$ext"
patch -d "$ext" -p1 --batch -F0 < "$sys/kernel/patches/opd2515-runtime-speaker-calibration.patch"
for target in splash speaker-id speaker-card speaker-amdb speaker-apm speaker-fe speaker-lpass wifi; do
    opts=()
    if [[ "$target" == wifi ]]; then
        opts=(CONFIG_ATH12K_AHB=y KCFLAGS=-DCONFIG_ATH12K_AHB=1)
    fi
    "${build[@]}" M="$ext/$target" "${opts[@]}" modules
done
install -m 0644 "$ext/splash/opd2515_splashfb.ko" "$ext/speaker-id/opd2515-speaker-id.ko" \
    "$ext/speaker-amdb/opd2515-speaker-amdb.ko" "$ext/speaker-apm/snd-q6apm.ko" \
    "$ext/wifi/ath12k.ko" "$ext/wifi/wifi7/ath12k_wifi7.ko" "$overrides/"
install -m 0644 "$ext/speaker-card/opd2515-speaker-card-probe.ko" "$overrides/opd2515-speaker-continuous.ko"
install -m 0644 "$ext/speaker-fe/q6apm-dai.ko" "$overrides/q6apm-dai-feedback.ko"
install -m 0644 "$ext/speaker-lpass/q6apm-lpass-dais.ko" "$overrides/q6apm-lpass-dais-feedback.ko"
aarch64-linux-gnu-strip --strip-debug "$overrides/"*.ko
for module in "$overrides/"*.ko; do
    [[ "$(modinfo -F vermagic "$module")" == "$release "* ]]
done
umask 077
here="$sys/armada/early-boot"
python3 -B "$here/build-initramfs.py" --modules "$modules/lib/modules/$release/kernel" \
    --overrides "$overrides" --runtime "$runtime" --efi-root-config --external-firmware \
    --external-speaker-calibration "${flags[@]}" --output "$ramdisk"
cpio -i --quiet --to-stdout -F "$ramdisk" init | grep -x "diagnostic_console=$console"
scripts/config --file "$out/.config" --set-str INITRAMFS_SOURCE "$ramdisk"
"${build[@]}" olddefconfig
tools/opd2515/check-armada-config.sh "$out/.config"
"${build[@]}" -o arch/arm64/boot/dts/qcom/molokai-oppo-ivy.dtb Image
gzip -dc "$out/usr/initramfs_inc_data" | cmp - "$ramdisk"
image="$out/arch/arm64/boot/Image"
scripts/extract-ikconfig "$image" > "$work/config"
cmp "$work/config" "$out/.config"
python3 -B "$here/efi/build-boot-pair.py" "$image" "$edk2" "$work/result" \
    --entry-name NativeTest203 --radio-dtb-template "$template"
cd "$work/result"
printf '%s  %s\n' ff9bd9c76ed3e63fb4957e2641d4c5425027bc5da4113742f3c3e6bf3d61dc7f NativeRadio.dtb | sha256sum -c -
cp "$artifacts/kernel-modules.tar.xz" .
sha256sum kernel-modules.tar.xz >> SHA256SUMS
sha256sum -c SHA256SUMS
printf 'NativeTest203 built in %s/result (USB diagnostic console=%s)\n' "$work" "$console"
