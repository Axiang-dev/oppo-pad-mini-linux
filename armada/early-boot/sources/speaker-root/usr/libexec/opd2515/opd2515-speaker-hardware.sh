#!/bin/bash
set -euo pipefail

assets=${1:?Speaker asset directory required}
run=${RUNTIME_DIRECTORY:?Use the speaker hardware systemd service}
fw=/sys/module/firmware_class/parameters/path
blacklist=/run/modprobe.d/opd2515-speaker-hardware.conf
stock=(q6apm_lpass_dais q6prm_clocks q6prm q6apm_dai snd_q6apm)
removed=()
loaded=()
listener=
udev_paused=
blacklist_created=
firmware_changed=
adsp_started=
amdb_loaded=
card_loaded=

# Probe order can change between boots. Only poll for observable readiness,
# never repeat the ADSP restart, firmware loads or speaker programming.
wait_for() {
    local attempts=$1 stage=$2
    shift 2
    while :; do
        if [[ -n $listener ]] && ! kill -0 "$listener" 2>/dev/null; then
            echo "Speaker Audio PD listener exited while waiting for $stage" >&2
            return 1
        fi
        if "$@"; then return 0; fi
        if (( attempts == 0 )); then
            echo "Timed out waiting for $stage" >&2
            return 1
        fi
        attempts=$((attempts - 1))
        sleep .2
    done
}

find_adsp() {
    for adsp in /sys/class/remoteproc/remoteproc*; do
        [[ -r $adsp/name && -r $adsp/state ]] || continue
        if [[ $(<"$adsp/name") == adsp ]]; then return 0; fi
    done
    return 1
}

listener_ready() {
    [[ -r /proc/$listener/wchan && $(<"/proc/$listener/wchan") == *poll* ]]
}

tr '\000' '\n' </sys/firmware/devicetree/base/compatible | grep -Fxq "oppo,opd2515"
cd "$assets"
sha256sum --strict -c SHA256SUMS
test ! -e "$blacklist"
test ! -d /sys/module/opd2515_speaker_card_probe
test ! -d /sys/module/opd2515_speaker_amdb
wait_for 10 "ADSP remote processor" find_adsp
initial_adsp_state=$(<"$adsp/state")
case "$initial_adsp_state" in
    offline) ;;
    running)
        # Native boot can start the DSP before userspace. Only take over
        # when no sound card has registered and no application can use it.
        if [[ -e /proc/asound/cards ]]; then
            grep -q 'no soundcards' /proc/asound/cards
        fi
        ;;
    *) echo "Cannot take over ADSP in state $initial_adsp_state" >&2; exit 1 ;;
esac
original_fw=$(<"$fw")

cleanup() {
    local rc=$? i
    trap - EXIT TERM INT
    if [[ -n $udev_paused ]]; then udevadm control --start-exec-queue || rc=1; fi
    if [[ -d /sys/module/opd2515_speaker_card_probe ]]; then
        [[ -n $card_loaded ]] || exit 1
        # An open client must close before ADSP can be stopped.
        rmmod opd2515_speaker_card_probe || exit 1
    fi
    # The AMDB GPR port must be released while the ADSP transport still exists.
    if [[ -d /sys/module/opd2515_speaker_amdb ]]; then
        [[ -n $amdb_loaded ]] || exit 1
        rmmod opd2515_speaker_amdb || exit 1
    fi
    if [[ -n $listener ]]; then
        kill "$listener" 2>/dev/null || :
        wait "$listener" 2>/dev/null || :
    fi
    if [[ -n $adsp_started && $(<"$adsp/state") = running ]]; then
        echo stop > "$adsp/state" || rc=1
    fi
    for ((i=${#loaded[@]}-1; i>=0; i--)); do
        if [[ -d /sys/module/${loaded[i]} ]]; then rmmod "${loaded[i]}" || rc=1; fi
    done
    if [[ -n $firmware_changed ]]; then printf '%s\n' "$original_fw" > "$fw" || rc=1; fi
    if [[ -n $blacklist_created ]]; then rm -f -- "$blacklist" || rc=1; fi
    for ((i=${#removed[@]}-1; i>=0; i--)); do
        modprobe -C /dev/null "${removed[i]}" || rc=1
    done
    exit "$rc"
}
trap cleanup EXIT
trap 'exit 0' TERM INT

mkdir -p "$run/dsp" "$run/firmware/qcom/molokai" /run/modprobe.d
calibration=/var/lib/opd2515/speaker-calibration
if [[ -f require-local-calibration ]]; then
    (
        cd "$calibration"
        sha256sum opd2515-vi.bin opd2515-nxp-profile-zero.bin | cmp - SHA256SUMS
        install -m 0600 opd2515-vi.bin opd2515-nxp-profile-zero.bin "$run/firmware/"
    )
fi
ln -s /usr/lib/firmware/qcom/opd2515 "$run/firmware/qcom/opd2515"
cp OPD2515-Speaker-feedback.bin "$run/firmware/qcom/molokai/OPD2515-Speaker-tplg.bin"
tar -xJf fastrpc-arm64.tar.xz --strip-components=1 -C "$run"
tar -xJf speaker-nxp-libs.tar.xz -C "$run/dsp"
if [[ -n $original_fw && -d $original_fw ]]; then
    # Preserve the firmware files already staged by the native boot flow.
    cp -asn "$original_fw"/. "$run/firmware/"
fi
printf '%s\n' "$run/firmware" > "$fw"
firmware_changed=1
printf 'blacklist %s\n' "${stock[@]}" > "$blacklist"
blacklist_created=1
udevadm control --stop-exec-queue
udev_paused=1
for module in "${stock[@]}"; do
    if [[ -d /sys/module/$module ]]; then
        rmmod "$module"
        removed+=("$module")
    fi
done

if [[ $initial_adsp_state = running ]]; then
    echo stop > "$adsp/state"
    [[ $(<"$adsp/state") = offline ]]
fi
echo start > "$adsp/state"
adsp_started=1
wait_for 25 "AudioReach GPR service" test -e /sys/bus/aprbus/devices/gprsvc:service:2:2
modprobe -C /dev/null snd-soc-core
insmod snd-q6apm.ko
loaded+=(snd_q6apm)
modprobe -C /dev/null q6prm-clocks
loaded+=(q6prm q6prm_clocks)

DSP_LIBRARY_PATH="$run/dsp" ADSP_LIBRARY_PATH="$run/dsp" LD_LIBRARY_PATH="$run/lib" \
    "$run/adsprpcd" audiopd adsp &
listener=$!
wait_for 25 "Audio PD listener" listener_ready

insmod opd2515-speaker-amdb.ko hold_registration=1
amdb_loaded=1
insmod q6apm-dai-feedback.ko
loaded+=(q6apm_dai)
insmod q6apm-lpass-dais-feedback.ko
loaded+=(q6apm_lpass_dais)
udevadm control --start-exec-queue
udev_paused=
insmod opd2515-speaker-continuous.ko auto_feedback_audition=1 output_slot=2 continuous_feedback=1 \
    route_pins=1 playback_sd1=1 feedback_capture=1 verify_amps=1 receiver_configured=1 \
    stock_idle_power=1 stock_tdm_input=1
card_loaded=1
# Registering the platform device can succeed before its I2C amps bind.
# Leave udev running so the kernel can complete a deferred probe.
wait_for 10 "OPD2515 ALSA speaker card" grep -qs OPD2515Speaker /proc/asound/cards
systemd-notify --ready --status="OPD2515 speaker card registered"
wait "$listener"
echo "Speaker Audio PD listener exited" >&2
exit 1
