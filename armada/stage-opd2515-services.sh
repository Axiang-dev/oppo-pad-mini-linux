#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
# Install the same board services in the source build and both seed-based paths.
set -euo pipefail

root=$(realpath -e -- "${1:?Pass a staging root}")
[[ "$root" != / && -d "$root/etc/systemd/system" ]]
assets="$(cd -- "$(dirname -- "$0")" && pwd)/device-config"
for path in etc/modprobe.d etc/opd2515 etc/systemd/system \
    etc/systemd/system/armada-controller-type.service.d var/lib/opd2515/usb-otg; do
    [[ "$(realpath -m -- "$root/$path")" == "$root/$path" ]]
done

install -D -m 0755 "$assets/bluetooth-address-setup" "$root/etc/opd2515/bluetooth-address-setup"
install -D -m 0755 "$assets/opd2515-usb-otg-load" "$root/etc/modprobe.d/opd2515-usb-otg-load"
install -D -m 0644 "$assets/opd2515-usb-otg.conf" "$root/etc/modprobe.d/opd2515-usb-otg.conf"
install -D -m 0755 "$assets/opd2515-otg-sleep-inhibit" "$root/var/lib/opd2515/usb-otg/opd2515-otg-sleep-inhibit"
install -D -m 0644 "$assets/90-opd2515-no-internal-controller.conf" \
    "$root/etc/systemd/system/armada-controller-type.service.d/90-opd2515-no-internal-controller.conf"

install -m 0644 "$assets/../../scripts/grow-armada.py" "$root/etc/opd2515/grow-armada.py"
install -m 0644 "$assets/turnip-proton.py" "$root/etc/opd2515/turnip-proton.py"
install -m 0644 "$assets/steam-setup.py" "$root/etc/opd2515/steam-setup.py"
install -m 0644 "$assets/opd2515-steam-setup.service" "$root/etc/systemd/system/opd2515-steam-setup.service"
units=(opd2515-steam-setup.path opd2515-grow.service opd2515-turnip.service opd2515-turnip.path
       opd2515-otg-sleep-inhibit.service opd2515-power-telemetry.service
       opd2515-xpad.service opd2515-playstation.service opd2515-bluetooth-address.service)
for unit in "${units[@]}"; do
    install -D -m 0644 "$assets/$unit" "$root/etc/systemd/system/$unit"
done
systemctl --root="$root" enable "${units[@]}"
