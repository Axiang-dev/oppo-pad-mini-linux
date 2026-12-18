#!/bin/sh
# Invoked over USB ACM on the splash control images.
set -eu

printf 'OPD2515_PROBE_START\n'
test -c /dev/tty1
test "$(busybox cat /sys/class/tty/tty0/active)" = tty1
test "$(busybox cat /sys/class/graphics/fb0/name)" = opd2515-splashf
test ! -e /sys/module/dispcc_kaanapali
test ! -e /sys/module/msm
mdss_status=disabled
if test "${1:-}" = takeover; then
    mdss_status=okay
fi
test "$(busybox tr -d '\000' < /sys/firmware/devicetree/base/soc@0/display-subsystem@9800000/status)" = "$mdss_status"

trace_dir=/sys/kernel/tracing
trace_event=$trace_dir/events/regmap/regmap_reg_write
if test "${1:-}" = trace; then
    mount -t tracefs tracefs "$trace_dir"
    printf '0\n' > "$trace_dir/tracing_on"
    printf '128\n' > "$trace_dir/buffer_size_kb"
    printf 'name == "9ba2000.clock-controller"\n' > "$trace_event/filter"
    printf '1\n' > "$trace_event/enable"
fi

printk=$(busybox cat /proc/sys/kernel/printk)
cursor_file=/sys/class/graphics/fbcon/cursor_blink
cursor=$(busybox cat "$cursor_file")
restore_console() {
    if test "${1:-}" = trace; then
        printf '0\n' > "$trace_dir/tracing_on"
        printf '0\n' > "$trace_event/enable"
    fi
    printf '%s\n' "$printk" > /proc/sys/kernel/printk
    printf '%s\n' "$cursor" > "$cursor_file"
}
trap 'restore_console "${1:-}"' EXIT
printf '1\n' > /proc/sys/kernel/printk
printf '0\n' > "$cursor_file"

show_frame() {
    printf 'OPD2515_SPLASH_FRAME %s\n' "$1"
    printf '\033[0;97;%sm\033[2J\033[H%s\n' "$2" "$1" > /dev/tty1
}

show_frame 'BEFORE DISPCC - BLUE' 44
sleep 8
if test "${1:-}" = unbound; then
    printf 'OPD2515_DISPCC_SKIPPED\n'
    red_frame='DISPCC UNBOUND - RED'
else
    printf 'OPD2515_DISPCC_LOADING\n'
    if test "${1:-}" = trace; then
        : > "$trace_dir/trace"
        printf '1\n' > "$trace_dir/tracing_on"
    fi
    load_result=0
    if test "${1:-}" = hold || test "${1:-}" = takeover; then
        busybox insmod /modules/dispcc-kaanapali.ko keep_splash_domains=1 || load_result=$?
    else
        busybox insmod /modules/dispcc-kaanapali.ko || load_result=$?
    fi
    if test "${1:-}" = trace; then
        printf '0\n' > "$trace_dir/tracing_on"
        printf 'OPD2515_DISPCC_TRACE_BEGIN\n'
        busybox cat "$trace_dir/per_cpu/cpu0/stats"
        busybox cat "$trace_dir/trace"
        printf 'OPD2515_DISPCC_TRACE_END\n'
    fi
    test "$load_result" -eq 0
    test -L /sys/bus/platform/drivers/dispcc-kaanapali/9ba2000.clock-controller
    printf 'OPD2515_DISPCC_BOUND\n'
    red_frame='AFTER DISPCC - RED'
fi
test "$(busybox cat /sys/class/graphics/fb0/name)" = opd2515-splashf
sleep 6
show_frame "$red_frame" 41
sleep 10
if test "${1:-}" = reglog || test "${1:-}" = hold || test "${1:-}" = takeover; then
    printf 'OPD2515_DISPCC_REGLOG_BEGIN\n'
    busybox dmesg | busybox grep -E '9ba2000\.clock-controller: ([[:xdigit:]]+ (<=|=>)|OPD2515 splash:)' || :
    printf 'OPD2515_DISPCC_REGLOG_END\n'
fi
test ! -e /sys/module/msm
if test "${1:-}" = unbound; then
    test ! -e /sys/module/dispcc_kaanapali
fi
