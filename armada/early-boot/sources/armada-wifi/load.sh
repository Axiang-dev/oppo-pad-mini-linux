#!/bin/sh
set -eu
base=/run/opd2515-armada/wifi
printf '%s' "$base/firmware" >/sys/module/firmware_class/parameters/path
while IFS= read -r module; do
    name=${module%.ko}
    name=$(printf '%s' "$name" | tr '-' '_')
    if [ ! -d "/sys/module/$name" ]; then
        # The 7.4 Armada driver imports qcom_serial_number before udev
        # loads socinfo. Older kernels can omit this dependency.
        if [ "$module" = ath12k.ko ] && [ ! -d /sys/module/socinfo ]; then
            deps=$(/usr/sbin/modinfo -F depends "$base/modules/$module")
            case ",$deps," in
                *,socinfo,*) /usr/sbin/modprobe socinfo ;;
            esac
        fi
        /usr/sbin/insmod "$base/modules/$module"
    fi
done <"$base/modules/load-order"
