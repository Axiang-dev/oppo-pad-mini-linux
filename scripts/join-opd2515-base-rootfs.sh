#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
set -euo pipefail
umask 077
export LC_ALL=C

if [[ $# != 1 ]]; then
    printf 'Usage: %s DOWNLOAD_DIRECTORY\n' "$0" >&2
    exit 2
fi

cd -- "$1"
image=armada-base.ext4.zst
test ! -e "$image"
shopt -s nullglob
parts=("$image".part-[0-9][0-9])
test "${#parts[@]}" -gt 0
sha256sum --strict -c PARTS.SHA256SUMS
tmp=$(mktemp --suffix=.partial "$image.XXXXXXXX")
trap 'rm -f -- "$tmp"' EXIT
cat -- "${parts[@]}" >"$tmp"
expected=$(awk -v file="$image" '$2 == file {print $1}' SHA256SUMS)
[[ "$expected" =~ ^[a-f0-9]{64}$ ]]
printf '%s  %s\n' "$expected" "$tmp" | sha256sum --strict -c -
awk '$2 == "opd2515-build.lock.json" {print}' SHA256SUMS | sha256sum --strict -c -
ln -- "$tmp" "$image"
