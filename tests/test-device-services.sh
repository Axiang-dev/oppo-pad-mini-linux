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
    target=multi-user.target
    if [[ "$unit" == playstation ]]; then target=bluetooth.service; fi
    mkdir -p "$units/$target.wants"
    ln -s "../opd2515-$unit.service" "$units/$target.wants/opd2515-$unit.service"
done
cat > "$units/opd2515-xpad.service" <<'EOF'
[Unit]
Description=Load the Xbox-compatible controller driver on OPD2515
ConditionKernelVersion=*-opd2515-*
ConditionPathExists=!/sys/module/xpad

[Service]
Type=oneshot
ExecStart=/usr/sbin/modprobe xpad
RemainAfterExit=yes

[Install]
WantedBy=multi-user.target
EOF
cat > "$units/opd2515-playstation.service" <<'EOF'
[Unit]
Description=Load the PlayStation HID driver on OPD2515
ConditionKernelVersion=*-opd2515-*
ConditionPathExists=!/sys/module/hid_playstation
Before=bluetooth.service

[Service]
Type=oneshot
ExecStartPre=/usr/sbin/modprobe led-class-multicolor
ExecStart=/usr/sbin/modprobe hid-playstation
RemainAfterExit=yes

[Install]
WantedBy=bluetooth.service
EOF
echo 'stale helper' > "$root/etc/opd2515/bluetooth-address-setup"
stage="$repo/armada/stage-opd2515-services.sh"
bash "$stage" "$root"
grep -Fxq max "$root/etc/opd2515/first-boot-size"
echo 96 > "$root/etc/opd2515/first-boot-size"
bash "$stage" "$root"
grep -Fxq 96 "$root/etc/opd2515/first-boot-size"
cmp "$assets/opd2515-usb-login.desktop" "$root/usr/share/applications/opd2515-usb-login.desktop"
cmp "$assets/opd2515-usb-login.service" "$units/opd2515-usb-login.service"
test ! -L "$units/multi-user.target.wants/opd2515-usb-login.service"
grep -Fxq 'ConditionPathExists=!/run/opd2515-armada/diagnostic-console' "$units/opd2515-usb-login.service"
grep -Fq 'ExecStart=/usr/bin/agetty ' "$units/opd2515-usb-login.service"
if grep -Eq 'autologin|skip-login|/bin/sh|^WantedBy=' "$units/opd2515-usb-login.service"; then exit 1; fi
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
for unit in bluetooth-address otg-sleep-inhibit power-telemetry; do
    file=opd2515-$unit.service
    cmp "$assets/$file" "$units/$file"
    test -L "$units/multi-user.target.wants/$file"
done
test ! -e "$units/opd2515-xpad.service"
test ! -e "$units/opd2515-playstation.service"
test ! -L "$units/multi-user.target.wants/opd2515-xpad.service"
test ! -L "$units/bluetooth.service.wants/opd2515-playstation.service"
echo custom > "$units/opd2515-xpad.service"
ln -s /dev/null "$units/opd2515-playstation.service"
bash "$stage" "$root"
grep -qx custom "$units/opd2515-xpad.service"
test "$(readlink "$units/opd2515-playstation.service")" = /dev/null
mv "$units/armada-controller-type.service.d" "$tmp/outside"
ln -s "$tmp/outside" "$units/armada-controller-type.service.d"
if bash "$stage" "$root"; then
    echo 'Accepted a service drop-in directory outside the staging root' >&2
    exit 1
fi
echo 'Board service staging passed'
