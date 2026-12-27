#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
set -euo pipefail

if [[ $# != 5 ]]; then
    printf 'Usage: %s ROOTFS BOOT_BUILD STOCK_FIRMWARE ADSP_FIRMWARE BT_ADDRESS_FILE\n' "$0" >&2
    exit 2
fi
root=$(realpath -e -- "$1")
boot=$(realpath -e -- "$2")
firmware=$(realpath -e -- "$3")
adsp=$(realpath -e -- "$4")
address=$(<"$5")
address=${address^^}
here=$(cd -- "$(dirname -- "$0")" && pwd)
assets="$here/device-config"

test "$root" != /
grep -qx 'ID=armada' "$root/usr/lib/os-release"
for path in etc usr/lib/firmware var/home/armada/.config; do
    test "$(realpath -m -- "$root/$path")" = "$root/$path"
done
if [[ ! "$address" =~ ^([0-9A-F]{2}:){5}[0-9A-F]{2}$ ||
      "$address" == 00:00:00:00:00:00 || "$address" == 02:00:00:00:00:00 ||
      $((16#${address:0:2} & 1)) != 0 ]]; then
    printf 'Invalid OPD2515 factory Bluetooth address file\n' >&2
    exit 1
fi

(
    cd "$boot/local-inputs"
    sha256sum --strict -c SHA256SUMS
)
python3 "$here/stage-opd2515-profile.py" "$root"
python3 "$here/stage-opd2515-performance.py" "$root"
bash "$here/stage-opd2515-swap.sh" "$root"
fw="$root/usr/lib/firmware"
for path in qcom qcom/opd2515 qca; do
    test "$(realpath -m -- "$fw/$path")" = "$fw/$path"
    install -d -m 0755 "$fw/$path"
done

ramdisk="$boot/inputs/rebuilt-autonomous.cpio"
external_firmware=0
if cpio -it --quiet -F "$ramdisk" | grep -Fx 'bin/early-firmware.paths' >/dev/null; then
    state="$root/var/lib/opd2515"
    test "$(realpath -m -- "$state")" = "$state"
    install -d -m 0755 "$state"
    if [[ -f "$boot/result/speaker-calibration-runtime" ]]; then
        grep -qx 1 "$boot/result/speaker-calibration-runtime"
        python3 "$here/early-boot/build-speaker-headers.py" "$firmware/speaker/acdb_cal.acdb" \
            "$state/speaker-calibration" --runtime-calibration
    fi
    python3 "$here/early-boot/initramfs_stock.py" "$firmware" "$state/early-firmware"
    external_firmware=1
fi
for name in gen80900_sqe.fw gen80900_aqe.fw gen80900_gmu.bin gen80900_zap.mbn; do
    if [[ "$external_firmware" == 0 ]]; then
        entry="lib/firmware/qcom/$name"
        if [[ "$name" == gen80900_zap.mbn ]]; then
            entry="lib/firmware/qcom/opd2515/$name"
        fi
        cpio -i --quiet --to-stdout -F "$ramdisk" "$entry" | cmp - "$firmware/vendor/$name"
    fi
    install -m 0644 "$firmware/vendor/$name" "$fw/qcom/opd2515/"
done

install -m 0644 "$firmware/odm/tp/ivy/vnd_tp_fw_main.bin" "$fw/"
radio="$boot/local-inputs/firmware"
if [[ -d "$firmware/qca" ]]; then
    for path in qca/ornbcscal10.b11 qca/ornbcscal10.bin qca/ornbtfw10.tlv qca/ornnv10.bin qcom/opd2515/qupv3fw.elf; do
        cmp "$firmware/$path" "$radio/$path"
    done
    radio="$firmware"
fi
for name in ornbcscal10.b11 ornbcscal10.bin ornbtfw10.tlv ornnv10.bin; do
    install -m 0644 "$radio/qca/$name" "$fw/qca/"
done
install -m 0644 "$radio/qcom/opd2515/qupv3fw.elf" "$fw/qcom/opd2515/"
bash "$here/stage-opd2515-adsp.sh" "$root" "$adsp"

# Module staging installs and enables the service before device personalization.
cmp "$assets/bluetooth-address-setup" "$root/etc/opd2515/bluetooth-address-setup"
cmp "$assets/opd2515-bluetooth-address.service" "$root/etc/systemd/system/opd2515-bluetooth-address.service"
install -m 0600 /dev/null "$root/etc/opd2515/bluetooth-address"
printf '%s\n' "$address" > "$root/etc/opd2515/bluetooth-address"

read -r uid gid < <(awk -F: '$1 == "armada" && $6 == "/var/home/armada" {print $3, $4}' "$root/etc/passwd")
test ! -e "$root/var/home/armada/.config/powerdevilrc"
install -D -m 0644 -o "$uid" -g "$gid" "$assets/powerdevilrc" "$root/var/home/armada/.config/powerdevilrc"
