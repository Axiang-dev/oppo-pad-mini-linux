#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
set -euo pipefail

if [[ $# != 7 ]]; then
    printf 'Usage: %s ROOTFS BOOT STOCK ADSP RPM_CACHE MONITOR_ASSETS BT_ADDRESS_FILE\n' "$0" >&2
    exit 2
fi

here=$(cd -- "$(dirname -- "$0")" && pwd)
bash "$here/stage-opd2515-modules.sh" "$1" "$2/result"
bash "$here/stage-opd2515-input.sh" "$1" "$5"
bash "$here/stage-opd2515-device.sh" "$1" "$2" "$3" "$4" "$7"
bash "$here/stage-opd2515-swap.sh" "$1"
bash "$here/stage-opd2515-monitor.sh" "$1" "$6"
