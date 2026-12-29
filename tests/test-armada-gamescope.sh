#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
# Optional argument: a read-only copy of the locked Armada rootfs.
set -euo pipefail
repo=$(cd "$(dirname "$0")/.." && pwd)
src=$repo/armada/device-config
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
wrapper=$tmp/usr/libexec/armada/opd2515-gamescope
icd=$tmp/usr/share/armada/turnip/devel/icd.aarch64.json
mkdir -p "$tmp/usr/bin" "$(dirname "$wrapper")"
awk 'length($1)==64 && $2 ~ /^\/usr\//' "$src/opd2515-gamescope" > "$tmp/digests"
test "$(wc -l < "$tmp/digests")" = 4
if [[ $# -gt 0 ]]; then
    (cd "$1" && sed 's|  /|  |' "$tmp/digests" | sha256sum --check --quiet)
    python3 -B - "$repo/armada/stage-opd2515-profile.py" "$1" <<'PY'
import hashlib
from pathlib import Path
import runpy
import sys

for name, digest in runpy.run_path(sys.argv[1])["GAMESCOPE_INPUTS"].items():
    if hashlib.sha256((Path(sys.argv[2]) / name).read_bytes()).hexdigest() != digest:
        sys.exit(f"unexpected Gamescope input: {name}")
PY
    launcher=$1/usr/share/gamescope-session-plus/gamescope-session-plus
    grep -Fq '${CLIENT_CONFIG_DIR_ETC}/${CLIENT} ${CLIENT_CONFIG_DIR_LOCAL}/${CLIENT}' "$launcher"
    grep -Fq 'export GAMESCOPE_INTERNAL_DEVICE_ID="${ARMADA_DEVICE_ID:-}"' "$launcher"
    grep -Fq 'GAMESCOPECMD="$(get_gamescope_binary)' "$launcher"
    grep -Fq 'unset-environment DISPLAY XAUTHORITY' "$1/usr/bin/gamescope-session-plus"
    grep -Fq 'if read -r -t 15 response_x_display response_wl_display <>"$socket"; then' "$launcher"
    grep -Fq 'export DISPLAY="$response_x_display"' "$launcher"
    grep -Fq 'export GAMESCOPE_WAYLAND_DISPLAY="$response_wl_display"' "$launcher"
    grep -Fq 'switch-to-desktop-mode' "$1/usr/libexec/os-session-select"
fi

# Substitute a synthetic file for each driver input. Exercise real sha256sum.
while read -r digest path; do
    mkdir -p "$(dirname "$tmp$path")"
    printf '%s' "$path" > "$tmp$path"
    printf 's|%s|%s|\n' "$digest" "$(sha256sum "$tmp$path" | cut -d' ' -f1)" >> "$tmp/fixture"
done < "$tmp/digests"
sed -f "$tmp/fixture" -e "s|/usr/|$tmp/usr/|g" "$src/opd2515-gamescope" > "$wrapper"
sed "s|/usr/|$tmp/usr/|g" "$src/opd2515-gamescope-session" > "$tmp/session"
cat > "$tmp/usr/bin/gamescope" <<'STUB'
#!/bin/bash
printf '%s\n' "$$" "$@" > "$0.args"
printf '%s|%s\n' "${VK_DRIVER_FILES-unset}" "${VK_ICD_FILENAMES-unset}"
exit "${STATUS:-0}"
STUB
cat > "$tmp/usr/bin/steamosctl" <<'STUB'
#!/bin/bash
printf '%s\n' "$@" >> "$0.args"
exit "${MANAGER_RC:-0}"
STUB
chmod 755 "$wrapper" "$tmp/usr/bin/"*

base=(env -i PATH=/usr/bin:/bin GAMESCOPE_INTERNAL_DEVICE_ID=oppo-pad-mini)
"${base[@]}" "$wrapper" --steam -R "socket with spaces" > "$tmp/result" &
pid=$!
wait "$pid"
diff -u <(printf '%s\n' "$pid" --steam -R "socket with spaces") "$tmp/usr/bin/gamescope.args"
test "$(cat "$tmp/result")" = "$icd|$icd"
test "$("${base[@]}" VK_DRIVER_FILES=/owner "$wrapper" --steam)" = '/owner|unset'
test "$("${base[@]}" VK_ICD_FILENAMES= "$wrapper" --steam)" = 'unset|'
test "$("${base[@]}" VK_LOADER_DRIVERS_SELECT=owner "$wrapper" --steam)" = 'unset|unset'
test "$("${base[@]}" GAMESCOPE_INTERNAL_DEVICE_ID=other "$wrapper" --steam)" = 'unset|unset'
for arg in --help --version --prefer-vk-device --prefer-vk-device=owner --; do
    test "$("${base[@]}" "$wrapper" "$arg")" = 'unset|unset'
done
rc=0
"${base[@]}" STATUS=27 "$wrapper" --steam >/dev/null || rc=$?
test "$rc" = 27
while read -r _ path; do
    printf changed >> "$tmp$path"
    test "$("${base[@]}" "$wrapper" --steam)" = 'unset|unset'
    printf '%s' "$path" > "$tmp$path"
done < "$tmp/digests"

# Use the pinned launcher's set -a, override order and FIFO read semantics.
# No Steam process, session bus or GPU required.
cat > "$tmp/launch" <<'LAUNCH'
set -eu
ARMADA_DEVICE_ID=oppo-pad-mini
case "$1" in
    other) ARMADA_DEVICE_ID=other ;;
    early) GAMESCOPE_BIN=/opt/custom ;;
    command) GAMESCOPECMD='/opt/owner --steam' ;;
    trap) trap 'echo owner > "$2.owner"' EXIT ;;
    prefs) OUTPUT_CONNECTOR=DP-2 ORIENTATION=left TOUCH_MODE=1 ;;
esac
set -a
source "$2"
set +a
[[ ! -v VK_DRIVER_FILES && ! -v VK_ICD_FILENAMES ]] || exit 90
case "$1" in
    other) [[ ! -v GAMESCOPE_BIN ]] && exit 0; exit 91 ;;
    early) [[ $GAMESCOPE_BIN == /opt/custom && ! -v TOUCH_MODE ]] && exit 0; exit 92 ;;
    command) [[ $GAMESCOPECMD == '/opt/owner --steam' && ! -v GAMESCOPE_BIN ]] && exit 0; exit 95 ;;
    prefs) [[ "$OUTPUT_CONNECTOR $ORIENTATION $TOUCH_MODE" == 'DP-2 left 1' ]] && exit 0; exit 93 ;;
esac
[[ $GAMESCOPE_BIN == "$3" && "$OUTPUT_CONNECTOR $ORIENTATION $TOUCH_MODE" == '*,DSI-1 normal 4' ]] || exit 94
GAMESCOPECMD="$GAMESCOPE_BIN --steam"
if [[ $1 == repeated ]]; then
    short_session_recover
    exit 1
fi
gamescope_pid=123
socket=$2.fifo
mkfifo "$socket"
exec 3<>"$socket"
unlink "$socket"
case "$1" in
    normal|teardown) printf ':0 gamescope-0\n' >&3 ;;
    partial) printf ':0' >&3 ;;
    truncated) printf ':0 gamescope-0' >&3 ;;
    late) GAMESCOPECMD='/opt/owner --steam' ;;
    shutdown) SHUTDOWN_SENTINEL=$2 ;;
    reboot) REBOOT_SENTINEL=$2 ;;
    manager-failure) export MANAGER_RC=1 ;;
esac
if read -r -t 0.1 response_x_display response_wl_display <&3; then
    export DISPLAY="$response_x_display"
    export GAMESCOPE_WAYLAND_DISPLAY="$response_wl_display"
    if [[ $1 == normal ]]; then exit 0; fi
fi
exit 1
LAUNCH
check_session() {
    local rc=0 log=$tmp/usr/bin/steamosctl.args
    : > "$log"
    env -i PATH=/usr/bin:/bin bash "$tmp/launch" "$1" "$tmp/session" "$wrapper" || rc=$?
    test "$rc" = "$2"
    test "$(cat "$log")" = "${3-}"
}
for scenario in normal prefs early command other; do check_session "$scenario" 0; done
for scenario in late teardown shutdown reboot trap; do check_session "$scenario" 1; done
test "$(cat "$tmp/session.owner")" = owner
for scenario in timeout partial truncated repeated; do
    check_session "$scenario" 1 switch-to-desktop-mode
done
check_session manager-failure 1 switch-to-desktop-mode 2>"$tmp/error"
grep -Fxq 'OPD2515 could not select the desktop session' "$tmp/error"
echo 'Gamescope driver, session defaults and desktop fallback fixtures passed'
