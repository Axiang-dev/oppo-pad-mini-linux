#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
set -euo pipefail
root=$(realpath -e -- "${1:?staging root}")
[[ "$root" != / ]]
assets=$(cd -- "$(dirname -- "$0")/device-config" && pwd)
rule=60-block-scheduler.rules
vendor="$root/usr/lib/udev/rules.d/$rule"
target="$root/etc/udev/rules.d/$rule"
# Boot-only add-ons contain no distribution udev policy.
if [[ ! -e "$vendor" && ! -L "$vendor" ]]; then
    [[ ! -e "$target" && ! -L "$target" ]]
    exit
fi
for path in "$vendor" "$target" "$root/etc/opd2515"; do
    [[ $(realpath -m -- "$path") == "$path" && ! -L "$path" ]]
done
# Shadow only the pinned rule. Keep the original body for removable drives.
expected=05cda1baec9b869bbc6371b75462aa5e2cff2165e49778f19955dcb3bf09b54e
printf '%s  %s\n' "$expected" "$vendor" | sha256sum -c -
new=$(mktemp)
trap 'unlink "$new"' EXIT
cat > "$new" <<'RULE'
ACTION=="add", SUBSYSTEM=="block", ENV{DEVTYPE}=="disk", KERNEL=="sd[a-z]", KERNELS=="1d84000.ufs", RUN+="/usr/bin/sh /etc/opd2515/ufs-scheduler %k", GOTO="opd2515_ufs_end"
RULE
cat "$vendor" >> "$new"
echo 'LABEL="opd2515_ufs_end"' >> "$new"
if [[ -e "$target" ]]; then
    cmp "$new" "$target"
fi
install -D -m 0755 "$assets/opd2515-ufs-scheduler" "$root/etc/opd2515/ufs-scheduler"
install -D -m 0644 "$new" "$target"
