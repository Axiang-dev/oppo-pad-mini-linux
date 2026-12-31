#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
# Install the same board services in the source build and both seed-based paths.
set -euo pipefail

root=$(realpath -e -- "${1:?Pass a staging root}")
[[ "$root" != / && -d "$root/etc/systemd/system" ]]
assets="$(cd -- "$(dirname -- "$0")" && pwd)/device-config"
bash "$assets/../stage-opd2515-ufs.sh" "$root"
for path in usr/share/applications etc/modprobe.d etc/opd2515 etc/systemd/system \
    etc/systemd/system/armada-controller-type.service.d var/lib/opd2515/usb-otg; do
    [[ "$(realpath -m -- "$root/$path")" == "$root/$path" ]]
done

install -D -m 0755 "$assets/bluetooth-address-setup" "$root/etc/opd2515/bluetooth-address-setup"
install -D -m 0755 "$assets/opd2515-usb-otg-load" "$root/etc/modprobe.d/opd2515-usb-otg-load"
install -D -m 0644 "$assets/opd2515-usb-otg.conf" "$root/etc/modprobe.d/opd2515-usb-otg.conf"
install -D -m 0755 "$assets/opd2515-otg-sleep-inhibit" "$root/var/lib/opd2515/usb-otg/opd2515-otg-sleep-inhibit"
install -D -m 0644 "$assets/90-opd2515-no-internal-controller.conf" \
    "$root/etc/systemd/system/armada-controller-type.service.d/90-opd2515-no-internal-controller.conf"

# An operator can choose a smaller root before packaging. Preserve a previous choice.
size="$root/etc/opd2515/first-boot-size"
[[ ! -L "$size" && ( ! -e "$size" || -f "$size" ) ]]
if [[ ! -e "$size" ]]; then
    printf 'max\n' > "$size"
fi
# No enable link. A local administrator starts a single password login.
install -D -m 0644 "$assets/opd2515-usb-login.service" "$root/etc/systemd/system/opd2515-usb-login.service"
install -D -m 0644 "$assets/opd2515-usb-login.desktop" "$root/usr/share/applications/opd2515-usb-login.desktop"

install -m 0644 "$assets/../../scripts/grow-armada.py" "$root/etc/opd2515/grow-armada.py"
install -m 0644 "$assets/turnip-proton.py" "$root/etc/opd2515/turnip-proton.py"
install -m 0644 "$assets/steam-setup.py" "$root/etc/opd2515/steam-setup.py"
install -m 0644 "$assets/opd2515-steam-setup.service" "$root/etc/systemd/system/opd2515-steam-setup.service"
units=(opd2515-steam-setup.path opd2515-grow.service opd2515-turnip.service opd2515-turnip.path
       opd2515-otg-sleep-inhibit.service opd2515-power-telemetry.service
       opd2515-bluetooth-address.service)
for unit in "${units[@]}"; do
    install -D -m 0644 "$assets/$unit" "$root/etc/systemd/system/$unit"
done
systemctl --root="$root" enable "${units[@]}"

# Armada preloads hid_playstation. udev resolves xpad from the USB interface.
# Old add-ons may still enable both units. Respect local overrides and masks.
retire_preload() {
    local file=opd2515-$1.service dir="$root/etc/systemd/system" path wants digest
    path="$dir/$file"
    wants="$dir/$2.wants"
    [[ -f "$path" && ! -L "$path" ]] || return 0
    digest=$(sha256sum < "$path")
    [[ ${digest%% *} == "$3" || ${digest%% *} == "$4" ]] || return 0
    [[ ! -L "$wants" ]] || return 1
    if [[ -L "$wants/$file" ]]; then
        case $(readlink "$wants/$file") in
            ../"$file"|/etc/systemd/system/"$file") unlink "$wants/$file" ;;
            *) return 0 ;;
        esac
    elif [[ -e "$wants/$file" ]]; then
        return 0
    fi
    unlink "$path"
}

# xpad (maintenance and Preview 2)
retire_preload xpad multi-user.target \
    1baa5b66ff087268ec4092ed1879e2003e7acaf7888d1d29dc160bb57479ce86 \
    62217317fff21cc2f71c8de2e0839556203c84240752bb8133bc710965bc8151

# playstation (maintenance and Preview 2)
retire_preload playstation bluetooth.service \
    954821a5f384e0904610c40e3394860f91f461d3a40c628c3da55d35c02f30fe \
    87f86ee4e3b4bbe200f771aa1b06fc8aa148ab12dbb24ae69566b003ea56d39a
