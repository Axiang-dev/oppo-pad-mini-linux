#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
# Exercise service refresh on a seed carrying obsolete units, without a tablet.
set -euo pipefail
repo=$(cd -- "$(dirname -- "$0")/.." && pwd)
assets="$repo/armada/device-config"
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
root="$tmp/root"
units="$root/etc/systemd/system"
mkdir -p "$units" "$root/etc/opd2515" "$root/usr/lib/systemd/system"
for target in multi-user.target bluetooth.service; do
    printf '[Unit]\nDescription=Test target\n' > "$root/usr/lib/systemd/system/$target"
done
for unit in xpad playstation; do
    echo 'ConditionKernelVersion=*-opd2515-diag68' > "$units/opd2515-$unit.service"
done
echo 'stale helper' > "$root/etc/opd2515/bluetooth-address-setup"
stage="$repo/armada/stage-opd2515-services.sh"
bash "$stage" "$root"
bash "$stage" "$root"
cmp "$assets/bluetooth-address-setup" "$root/etc/opd2515/bluetooth-address-setup"
cmp "$assets/opd2515-usb-otg-load" "$root/etc/modprobe.d/opd2515-usb-otg-load"
for file in opd2515-steam-setup.path opd2515-grow.service opd2515-turnip.service opd2515-turnip.path; do
    test -L "$units/multi-user.target.wants/$file"
    cmp "$assets/$file" "$units/$file"
done
cmp "$assets/steam-setup.py" "$root/etc/opd2515/steam-setup.py"
cmp "$assets/opd2515-steam-setup.service" "$units/opd2515-steam-setup.service"
cmp "$repo/scripts/grow-armada.py" "$root/etc/opd2515/grow-armada.py"
python3 -B "$repo/tests/test-turnip.py" "$root/etc/opd2515/turnip-proton.py"
for unit in xpad playstation bluetooth-address otg-sleep-inhibit power-telemetry; do
    file=opd2515-$unit.service
    cmp "$assets/$file" "$units/$file"
    target=multi-user.target
    if [[ "$unit" == playstation ]]; then target=bluetooth.service; fi
    test -L "$units/$target.wants/$file"
done
release=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["kernel"]["release"])' \
    "$repo/armada/opd2515-build.lock.json")
for unit in xpad playstation; do
    pattern=$(sed -n 's/^ConditionKernelVersion=//p' "$units/opd2515-$unit.service")
    # Match the unit's literal glob against both OPD2515 ABIs.
    # shellcheck disable=SC2053
    [[ "$release" == $pattern && 7.4.0-rc1-opd2515-diag68 == $pattern && 7.4.0-generic != $pattern ]]
done
mv "$units/armada-controller-type.service.d" "$tmp/outside"
ln -s "$tmp/outside" "$units/armada-controller-type.service.d"
if bash "$stage" "$root"; then
    echo 'Accepted a service drop-in directory outside the staging root' >&2
    exit 1
fi
echo 'Board service staging passed'
