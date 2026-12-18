#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
set -euo pipefail

if [[ $# != 1 ]]; then
    printf 'Usage: %s RUNTIME_OUTPUT\n' "$0" >&2
    exit 2
fi
here=$(cd -- "$(dirname -- "$0")" && pwd)
compiler=${CROSS_COMPILE:-aarch64-linux-gnu-}gcc
mkdir -p -- "$1"
for name in hbp_input gpu-reboot-guard return-bootloader; do
    test ! -e "$1/$name"
done
flags=(-std=gnu11 -Os -Wall -Wextra -Werror -static -s)
"$compiler" "${flags[@]}" -o "$1/hbp_input" "$here/helpers/hbp_input.c"
"$compiler" "${flags[@]}" -o "$1/gpu-reboot-guard" "$here/helpers/reboot_guard.c"
"$compiler" -static -O2 -Wall -Wextra -Werror \
    -o "$1/return-bootloader" "$here/../../device/opd2515/initramfs/return-bootloader.c"
