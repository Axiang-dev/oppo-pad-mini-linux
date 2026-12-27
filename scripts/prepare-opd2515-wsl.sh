#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
set -euo pipefail
umask 077

if [[ $# != 3 && $# != 5 ]]; then
    printf 'Usage: %s ADB_SERIAL WINDOWS_ADB_PATH WSL_USER_ID [agent WINDOWS_DTB_PATH_OR_DASH]\n' "$0" >&2
    exit 2
fi
test "$(id -u)" = 0
grep -qx 'VERSION_CODENAME=noble' /etc/os-release
test "$(uname -m)" = x86_64
repo=$(cd -- "$(dirname -- "$0")/.." && pwd)
serial=$1
owner=$3
[[ "$owner" =~ ^[0-9]+$ ]]
group=$(id -g "$owner")
export OPD2515_ADB
OPD2515_ADB=$(wslpath -a -u "$2")
test -x "$OPD2515_ADB"

template=-
inspect=(--check-layout)
if [[ $# == 5 ]]; then
    test "$4" = agent
    inspect=(--inspect-install)
    if [[ "$5" != - ]]; then
        template=$(wslpath -a -u "$5")
        inspect+=(--local-template "$template")
    fi
    export OPD2515_EXTERNAL_SPEAKER=1
fi
python3 "$repo/scripts/collect-opd2515-coloros.py" --adb "$OPD2515_ADB" --serial "$serial" "${inspect[@]}"

dependencies=(
    ca-certificates curl git python3 cpio device-tree-compiler kmod systemd clang lld patch
    gcc-aarch64-linux-gnu g++-aarch64-linux-gnu binutils-aarch64-linux-gnu
    make bc bison flex libssl-dev libelf-dev libc6-dev-arm64-cross pahole
    autoconf automake libtool pkg-config m4 alsa-utils
    umoci skopeo libarchive-tools qemu-user-static e2fsprogs xz-utils zstd rsync
)
missing=()
for package in "${dependencies[@]}"; do
    if [[ "$(dpkg-query -W -f='${db:Status-Status}' "$package" 2>/dev/null)" != installed ]]; then
        missing+=("$package")
    fi
done
if (( ${#missing[@]} )); then
    apt-get update
    DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends "${missing[@]}"
fi

session=$(mktemp -d /var/tmp/opd2515-install.XXXXXXXX)
printf 'Private WSL build directory: %s\n' "$session"
apt_dir="$session/fastrpc-apt"
mkdir -p "$apt_dir/lists/partial"
cat > "$apt_dir/sources.list" <<'EOF'
deb [arch=amd64 signed-by=/usr/share/keyrings/ubuntu-archive-keyring.gpg] https://archive.ubuntu.com/ubuntu noble main universe
deb [arch=arm64 signed-by=/usr/share/keyrings/ubuntu-archive-keyring.gpg] https://ports.ubuntu.com/ubuntu-ports noble main
deb [arch=arm64 signed-by=/usr/share/keyrings/ubuntu-archive-keyring.gpg] https://ports.ubuntu.com/ubuntu-ports noble-updates main
deb [arch=arm64 signed-by=/usr/share/keyrings/ubuntu-archive-keyring.gpg] https://ports.ubuntu.com/ubuntu-ports noble-security main
EOF
export OPD2515_FASTRPC_APT_CONFIG="$apt_dir/apt.conf"
cat > "$OPD2515_FASTRPC_APT_CONFIG" <<EOF
APT::Architectures { "amd64"; "arm64"; };
Dir::Etc::sourcelist "$apt_dir/sources.list";
Dir::Etc::sourceparts "-";
Dir::State::lists "$apt_dir/lists";
EOF
apt-get -c "$OPD2515_FASTRPC_APT_CONFIG" update

bash "$repo/armada/build-opd2515-from-source.sh" \
    "$serial" - - - - "$template" - - "$session/work" "$session/package"
# Windows accesses the share as this distribution's default user.
chown "$owner:$group" "$session" "$session/package" "$session/package/"*
printf 'OPD2515_PACKAGE_READY=%s\n' "$(wslpath -w "$session/package")"
