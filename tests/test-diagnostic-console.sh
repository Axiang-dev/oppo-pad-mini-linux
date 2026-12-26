#!/usr/bin/env bash
set -euo pipefail
repo=$(cd "$(dirname "$0")/.." && pwd)
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
src="$repo/armada/early-boot/sources/bin/boot-armada"
sh -n "$src"
sed -n '/^if .*diagnostic-console.*then$/,/^fi$/p' "$src" > "$tmp/console.sh"
bb=$(command -v env)
export bb
base="$tmp/base"
mkdir "$base"
fail() { echo "$*" >&2; exit 1; }
for variant in public debug; do
    units="$tmp/$variant"
    mkdir "$units"
    unit=opd2515-armada-console.service
    hook="$units/systemd-suspend.service.d/opd2515-console.conf"
    if [[ $variant == debug ]]; then touch "$base/diagnostic-console"; fi
    # shellcheck disable=SC1090,SC1091
    source "$tmp/console.sh"
    if [[ $variant == public ]]; then
        test "$(readlink "$units/$unit")" = /dev/null
        test ! -e "$hook"
    else
        test "$units/opd2515-armada-probe.target.wants/$unit" -ef "$units/$unit"
        grep -qx 'ConditionPathExists=/run/opd2515-armada/diagnostic-console' "$units/$unit"
        grep -qx 'Restart=always' "$units/$unit"
        grep -Fxq "ExecStartPost=-/usr/bin/systemctl --no-block try-restart $unit" "$hook"
        SYSTEMD_UNIT_PATH="$units:" systemd-analyze verify "$units/$unit" systemd-suspend.service
    fi
done
echo 'Public mask and diagnostic resume rule passed'
