#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
# Resolve the combined desktop candidate's dependencies in an unpacked module
# archive. Never insert modules or apply the host's modprobe configuration.
set -euo pipefail
root=$(realpath -e -- "${1:?Pass an unpacked kernel module archive root}")
release=${2:?Pass its expected kernel release}
[[ "$root" != / && "$release" =~ ^[0-9][a-zA-Z0-9._+-]+$ ]]
tree="$root/lib/modules/$release"
[[ $(realpath -e -- "$tree") == "$tree" && -s "$tree/modules.dep.bin" ]]
unset MODPROBE_OPTIONS
declare -A seen=()
modules=(snd_pcm snd_seq snd_seq_midi iio_trig_hrtimer rfcomm rndis_host
         erofs cifs hid_steam hid_sony hid_playstation hid_nintendo xpad
         cpufreq_conservative btqca hci_uart ucsi_glink)
failed=0
for name in "${modules[@]}"; do
    # Some kmod builds return zero even when a dependency is missing.
    # Parse diagnostics with the plan so a partial result cannot pass.
    if ! plan=$(modprobe -C /dev/null -d "$root" -S "$release" --show-depends "$name" 2>&1); then
        echo "Cannot resolve $name for $release" >&2
        failed=1
        continue
    fi
    [[ "$plan" == *"insmod "* ]] || { echo "No module for $name" >&2; exit 1; }
    while IFS= read -r line; do
        case "$line" in
            builtin\ *) continue ;;
            "insmod $tree/kernel/"*.ko*) ;;
            *) echo "Unexpected module resolution for $name" >&2; exit 1 ;;
        esac
        file=${line#insmod }
        file=${file%"${file##*.ko}"}
        if [[ ! -s "$file" || $(realpath -e -- "$file") != "$file" ]]; then
            echo "Missing or redirected dependency for $name: $file" >&2
            exit 1
        fi
        [[ -z ${seen["$file"]+x} ]] || continue
        abi=$(modinfo -F vermagic "$file")
        [[ "$abi" == "$release "* ]] || { echo "Wrong ABI: $file" >&2; exit 1; }
        seen["$file"]=1
    done <<< "$plan"
done
(( failed == 0 )) || exit 1
printf 'Offline lookup passed for %d modules (%d unique objects) on %s\n' \
    "${#modules[@]}" "${#seen[@]}" "$release"
