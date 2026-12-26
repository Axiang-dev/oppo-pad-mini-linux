#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
set -euo pipefail

root=${1:?Pass a staging root}
release=${2:?Pass the kernel release}
tree="$root/usr/lib/modules/$release"
test -f "$tree/modules.dep.bin"
if [[ -n "$(find "$tree" \( -type f ! -perm -004 -o -type d ! -perm -005 \) -print -quit)" ]]; then
    echo "Unreadable module or index in $release" >&2
    exit 1
fi
for module in hci_uart btqca btbcm ucsi_glink qcom-spmi-adc5-gen3 pmic_glink \
              qcom_battmgr xpad led-class-multicolor hid-playstation; do
    abi=$(modinfo -b "$root" -k "$release" -F vermagic "$module")
    if [[ "$abi" != "$release "* ]]; then
        printf 'Unexpected module ABI for %s: %s\n' "$module" "$abi" >&2
        exit 1
    fi
done
# The OTG loader must match the connector driver's parameter interface.
modinfo -b "$root" -k "$release" -p ucsi_glink | grep '^opd2515_otg_enable:' >/dev/null
