#!/bin/sh
set +e

# Modules are shipped inside this initramfs; userdata is never touched.
MODDIR=/modules

log() {
    printf '%s\n' "$*"
    printf '%s\n' "$*" >/dev/kmsg
}

log 'OPD2515 ivy display load start'

load_module() {
    name=$1
    shift
    busybox insmod "$MODDIR/$name" "$@"
    ret=$?
    log "OPD2515 ivy module $name ret $ret"
    return "$ret"
}

for module in \
    cec.ko \
    drm_exec.ko \
    gpu-sched.ko \
    drm_gpuvm.ko \
    drm_client_lib.ko \
    mdt_loader.ko \
    ubwc_config.ko \
    drm_display_helper.ko \
    dispcc-kaanapali.ko; do
    load_module "$module" || log "OPD2515 ivy dependency failed $module"
done

load_module panel-novatek-nt37801.ko
panel_ret=$?

load_module msm.ko
msm_ret=$?

# --- EXP-099 touch: Geni SPI master + Goodix Berlin (GT9966) --------------
# Loaded after msm so the display path is never delayed by touch probing.
# GPI DMA must be up first: spi-geni-qcom refuses to probe without a DMA ch.
load_module gpi.ko
load_module spi-geni-qcom.ko
load_module goodix_berlin_core.ko
load_module goodix_berlin_spi.ko
touch_ret=$?
log "OPD2515 ivy touch modules ret $touch_ret"

log 'OPD2515 ivy display load returned'
if [ "$msm_ret" -ne 0 ]; then
    exit "$msm_ret"
fi
exit "$panel_ret"
