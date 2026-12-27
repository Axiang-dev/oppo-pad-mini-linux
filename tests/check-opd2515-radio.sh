#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
# Audit the kernel's built-in board DTB, not the EFI memory handoff template.
set -euo pipefail
dtb=${1:?Pass the compiled verified-board.dts as a DTB}
uart=/soc@0/geniqup@8c0000/serial@898000
bt=$uart/bluetooth
wifi=/soc@0/wifi@17010040
rsc=/soc@0/rsc@18900000

fail() { printf 'OPD2515 radio: %s\n' "$*" >&2; exit 1; }
for node in "$uart" "$bt" "$wifi"; do
    state=$(fdtget -t s -d okay "$dtb" "$node" status)
    [[ $state == okay || $state == ok ]] || fail "$node disabled"
done
[[ $(fdtget -t s "$dtb" / model) == 'OPPO Pad Mini OPD2515' ]] || fail 'wrong board'
[[ $(fdtget -t s "$dtb" "$bt" compatible) == qcom,wcn7750-bt ]] || fail 'wrong BT node'
[[ $(fdtget -t s "$dtb" "$wifi" compatible) == qcom,wcn7750-wifi ]] || fail 'wrong Wi-Fi node'

check_supply() {
    local supply=$1 path=$2 shared=${3:-} provider ref actual
    provider="$rsc/regulators-$path"
    ref=$(fdtget -t x "$dtb" "$provider" phandle)
    [[ $ref =~ ^[1-9a-f][0-9a-f]*$ && $ref != ffffffff ]] || fail "invalid phandle on $provider"
    actual=$(fdtget -t x "$dtb" "$bt" "$supply-supply")
    [[ $actual == "$ref" ]] || fail "BT $supply should use $provider"
    if [[ -n $shared ]]; then
        actual=$(fdtget -t x "$dtb" "$wifi" "$shared-supply")
        [[ $actual == "$ref" ]] || fail "Wi-Fi $shared should share BT $supply"
    fi
}

check_supply vddio   d/ldo3  vdd-1.2-io
check_supply vddaon  d/ldo2  vdd-1.8-io
check_supply vdddig  d/smps2 vdd-cx-mx
check_supply vddrfa1 d/smps4 vdd-1.8-xo
check_supply vddrfa2 f/smps4 vdd-1.3-rfa
check_supply vddipa  d/smps3
for node in "$bt" "$wifi"; do
    count=$(fdtget -p "$dtb" "$node" | grep -c -- '-supply$')
    expected=6
    if [[ $node == "$wifi" ]]; then expected=5; fi
    [[ $count == "$expected" ]] || fail "review changed supply count on $node"
done
printf 'OPD2515 WCN7750 board map passed (6 BT supplies, 5 shared with Wi-Fi)\n'
