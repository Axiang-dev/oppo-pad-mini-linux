#!/bin/sh
# Compare firmware scanout and native MSM in one diagnostic boot.
set -eu

phase() {
    printf '\nOPD2515_TAKEOVER %s uptime=' "$1"
    busybox cat /proc/uptime
}

phase SPLASH_CONTROL
/bin/sh /modules/splash-clock-probe.sh takeover

printk=$(busybox cat /proc/sys/kernel/printk)
report() {
    printf '%s\n' "$printk" > /proc/sys/kernel/printk
    printf '\nOPD2515_TAKEOVER_KERNEL_LOG\n'
    busybox dmesg | busybox grep -iE 'OPD2515.*(disp|dsi|dpu|xn254|takeover)|\[drm:|msm_drm|msm-kms|smmu.*fault|iommu.*fault|probe.*failed|under(flow|run)' || :
}
trap report EXIT
printf '1\n' > /proc/sys/kernel/printk

# fbcon holds a reference to splashfb while it owns the VT.
fbcon=
for console in /sys/class/vtconsole/vtcon*; do
    case "$(busybox cat "$console/name")" in
        *'frame buffer device') fbcon=$console; break ;;
    esac
done
test -n "$fbcon"
test "$(busybox cat "$fbcon/bind")" = 1
test ! -e /sys/module/msm
phase SPLASH_DETACH_BEGIN
printf '0\n' > "$fbcon/bind"
busybox rmmod opd2515_splashfb
test ! -e /sys/module/opd2515_splashfb
test ! -e /sys/class/graphics/fb0
phase SPLASH_DETACH_DONE

phase NATIVE_MODULES_BEGIN
/bin/sh /modules/load-native-display.sh
phase NATIVE_MODULES_RETURNED
for attempt in 1 2 3 4 5 6 7 8 9 10; do
    test -r /sys/class/graphics/fb0/name && break
    sleep 1
done
test "$(busybox cat /sys/class/graphics/fb0/name)" = msm-kmsdrmfb
test -c /dev/dri/card0
if test "$(busybox cat "$fbcon/bind")" = 0; then
    printf '1\n' > "$fbcon/bind"
fi
test "$(busybox cat "$fbcon/bind")" = 1
phase NATIVE_FB_READY
/bin/sh /modules/display-probe.sh quiet-cursor
phase NATIVE_FRAMES_DONE
