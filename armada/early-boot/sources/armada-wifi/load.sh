#!/bin/sh
set -eu
base=/run/opd2515-armada/wifi
printf '%s' "$base/firmware" >/sys/module/firmware_class/parameters/path
while IFS= read -r module; do
    name=${module%.ko}
    name=$(printf '%s' "$name" | tr '-' '_')
    if [ ! -d "/sys/module/$name" ]; then
        /usr/sbin/insmod "$base/modules/$module"
    fi
done <"$base/modules/load-order"
