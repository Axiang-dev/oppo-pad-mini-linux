#!/bin/sh
# Runs from the diag68 initramfs over the USB serial shell.
set -eu

test -c /dev/tty1
test "$(busybox cat /sys/class/graphics/fb0/name)" = msm-kmsdrmfb
test "$(busybox cat /sys/class/tty/tty0/active)" = tty1
busybox grep -q ' /sys/kernel/debug debugfs ' /proc/mounts ||
    mount -t debugfs debugfs /sys/kernel/debug

irq_file=/sys/kernel/debug/dri/0/debug/core_irq
test -r "$irq_file"
printk=$(busybox cat /proc/sys/kernel/printk)
cursor_blink=
cursor_file=/sys/class/graphics/fbcon/cursor_blink
restore_console() {
    printf '%s\n' "$printk" > /proc/sys/kernel/printk
    if test -n "$cursor_blink"; then
        printf '%s\n' "$cursor_blink" > "$cursor_file"
    fi
}
trap restore_console EXIT
printf '1\n' > /proc/sys/kernel/printk
if test "${1:-}" = quiet-cursor; then
    cursor_blink=$(busybox cat "$cursor_file")
    printf '0\n' > "$cursor_file"
    printf 'OPD2515_CURSOR_BLINK disabled (was %s)\n' "$cursor_blink"
fi

snapshot() {
    printf '\nOPD2515_SAMPLE %s uptime=' "$1"
    busybox cat /proc/uptime
    busybox cat "$irq_file"
    busybox md5sum /dev/fb0
}

show_frame() {
    printf '\nOPD2515_FRAME %s\n' "$1"
    printf '\033[0;97;%sm\033[2J\033[H%s\n' "$2" "$1" > /dev/tty1
}

snapshot idle_start
sleep 4
snapshot idle_end
show_frame 'A BLUE' 44
sleep 2
snapshot blue
sleep 12
show_frame 'B RED' 41
sleep 2
snapshot red
sleep 12
printf '\nOPD2515_TRANSPORT_LOG\n'
busybox dmesg | busybox grep -iE 'dsi_err_worker|FIFO_STATUS|TIMEOUT_STATUS|ACK_ERR_STATUS|PLL.*(failed|unlock)|smmu.*fault|iommu.*fault|underflow|underrun' || :
printf '\033[0m\033[2J\033[H' > /dev/tty1
