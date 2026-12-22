#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
set -euo pipefail
umask 077

if [[ $# != 1 ]]; then
    printf 'Usage: %s NEW_BOOT_ASSETS_DIRECTORY\n' "$0" >&2
    exit 2
fi

here=$(cd -- "$(dirname -- "$0")" && pwd)
output=$(realpath -m -- "$1")
test "$(id -u)" -eq 0
[[ ! -e "$output" && ! -L "$output" ]]
scratch=$(mktemp -d -- "$(dirname -- "$output")/.opd2515-boot.XXXXXXXX")
trap 'rm -rf -- "$scratch"' EXIT
lock="$here/opd2515-build.lock.json"
read -r repository commit release < <(python3 - "$lock" <<'PY'
import json
import sys

with open(sys.argv[1], encoding="utf-8") as stream:
    kernel = json.load(stream)["kernel"]
print(kernel["repository"].removesuffix(".git"), kernel["commit"], kernel["release"])
PY
)
seed="$scratch/seed"
python3 "$here/../scripts/fetch-opd2515-release-assets.py" "$seed" \
    --asset NativeMulti.dtb --asset opd2515-system-addon.tar.xz
curl --fail --silent --show-error --location --retry 3 --connect-timeout 15 \
    --output "$scratch/kernel-source.tar.gz" "$repository/archive/$commit.tar.gz"
python3 "$here/early-boot/efi/fetch-edk2-headers.py" "$scratch/edk2"

bash "$here/fetch-opd2515-oci.sh" "$scratch/oci"
python3 "$here/unpack-rootfs.py" "$scratch/oci" "$scratch/oci/config.json" "$scratch/armada"
rm -rf -- "$scratch/oci"
bash "$here/early-boot/build-runtime.sh" "$scratch/armada/bundle/rootfs" "$scratch/runtime"
rm -rf -- "$scratch/armada"

boot="$scratch/boot"
bash "$here/early-boot/build-locked-kernel.sh" "$scratch/kernel-source.tar.gz" - \
    "$scratch/runtime" "$scratch/edk2" "$seed/NativeMulti.dtb" - "$boot" NativeArmadaLocal
ramdisk="$boot/inputs/rebuilt-autonomous.cpio"
cpio -it --quiet -F "$ramdisk" > "$scratch/cpio-files"
python3 - "$here/early-boot/layout.json" "$scratch/cpio-files" <<'PY'
import json
from pathlib import Path
import sys

recipe = json.loads(Path(sys.argv[1]).read_bytes())
files = set(Path(sys.argv[2]).read_text().splitlines())
private = {entry["path"] for entry in recipe if entry["kind"] in {"stock", "nxp"}}
if files & private:
    sys.exit("Public boot image contains a device firmware payload")
if not {"bin/early-firmware.paths", "bin/read-armada-root-config"} <= files:
    sys.exit("Public boot image is missing its device input helpers")
PY
cpio -i --quiet --to-stdout -F "$ramdisk" init | grep -qx 'diagnostic_console=0'
cpio -i --quiet --to-stdout -F "$ramdisk" bin/boot-armada > "$scratch/boot-armada"
grep -Fxq 'armada_uuid=' "$scratch/boot-armada"
grep -Fxq 'armada_partuuid=' "$scratch/boot-armada"

addon="$scratch/addon"
mkdir -- "$addon"
modules="usr/lib/modules/$release"
tar -xJf "$seed/opd2515-system-addon.tar.xz" -C "$addon" --numeric-owner --same-permissions \
    --exclude="$modules" --exclude="./$modules"
test ! -e "$addon/$modules"
tar -xJf "$boot/result/kernel-modules.tar.xz" -C "$addon/usr" --numeric-owner --same-permissions
ln -s usr/lib "$addon/lib"
depmod -b "$addon" "$release"
for module in btbcm btqca hci_uart ucsi_glink; do
    modinfo -b "$addon" -k "$release" -F vermagic "$module" | grep -E "^$release "
done
install -D -m 0755 -- "$here/device-config/bluetooth-address-setup" \
    "$addon/etc/opd2515/bluetooth-address-setup"
install -D -m 0644 -- "$here/device-config/opd2515-bluetooth-address.service" \
    "$addon/etc/systemd/system/opd2515-bluetooth-address.service"
for path in etc/opd2515/bluetooth-address var/lib/opd2515/early-firmware var/lib/opd2515/speaker-calibration; do
    [[ ! -e "$addon/$path" && ! -L "$addon/$path" ]]
done

assets="$scratch/assets"
mkdir -- "$assets"
names=(NativeArmadaLocal.efi NativeArmadaLocal.img NativeMulti.dtb NativeRadio.dtb)
for name in "${names[@]}"; do
    install -m 0644 -- "$boot/result/$name" "$assets/$name"
done
tar --sort=name --mtime=@0 --numeric-owner -cJf "$assets/opd2515-system-addon.tar.xz" \
    -C "$addon" etc usr var
install -m 0644 -- "$lock" "$assets/opd2515-build.lock.json"
(
    cd "$assets"
    sha256sum -- "${names[@]}" opd2515-system-addon.tar.xz opd2515-build.lock.json > SHA256SUMS
    sha256sum --strict -c SHA256SUMS
)
mv -T -- "$assets" "$output"
