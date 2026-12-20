#!/usr/bin/env bash
set -euo pipefail

if [[ $# != 2 ]]; then
    printf 'Usage: %s ROOTFS_COPY VERIFIED_RPM_CACHE\n' "$0" >&2
    exit 2
fi
dir=$(cd -- "$(dirname -- "$0")" && pwd)
assets="$dir/device-config/input"
root=$(realpath -e -- "$1")
if [[ "$2" == - ]]; then
    work=$(mktemp -d)
    trap 'rm -rf -- "$work"' EXIT
    cache="$work/rpms"
    python3 "$dir/fetch-fedora-rpms.py" "$assets/fcitx-rpms.SHA256SUMS" "$cache"
else
    cache=$(realpath -e -- "$2")
fi
test "$root" != /
grep -qx 'ID=armada' "$root/usr/lib/os-release"
test "$(realpath -e "$root/var/home/armada")" = "$root/var/home/armada"
test "$(realpath -e "$root/etc")" = "$root/etc"
test -x "$root/usr/bin/kwriteconfig6"
test -s "$root/usr/share/applications/org.kde.plasma.keyboard.desktop"
read -r uid gid < <(awk -F: '$1 == "armada" && $6 == "/var/home/armada" {print $3, $4}' "$root/etc/passwd")
profile="$root/var/home/armada"
for relative in .config/kwinrc .config/plasmakeyboardrc .config/fcitx5/profile \
    .config/systemd/user/opd-input-switch.service .local/libexec/opd-input-switch.py \
    .local/share/opd-input/physical.desktop; do
    test ! -e "$profile/$relative" && test ! -L "$profile/$relative"
done

rpm_dir="$root/var/lib/opd2515/fcitx-rpms"
mkdir -p "$rpm_dir"
(
    cd "$cache"
    sha256sum --strict -c "$assets/fcitx-rpms.SHA256SUMS"
    while read -r hash filename; do
        install -m 0644 -- "$filename" "$rpm_dir/"
    done < "$assets/fcitx-rpms.SHA256SUMS"
)
install -m 0644 "$assets/fcitx-rpms.SHA256SUMS" "$rpm_dir/SHA256SUMS"
(
    cd "$rpm_dir"
    sha256sum --strict -c SHA256SUMS
    diff -u <(awk '{print $2}' SHA256SUMS | LC_ALL=C sort) \
        <(printf '%s\n' ./*.rpm | LC_ALL=C sort)
)
install -D -m 0644 "$assets/opd-fcitx-packages.service" "$root/etc/systemd/system/opd-fcitx-packages.service"
systemctl --root="$root" enable opd-fcitx-packages.service

install -d -o "$uid" -g "$gid" "$profile/.config/"{fcitx5,systemd,systemd/user,systemd/user/plasma-workspace-wayland.target.wants} \
    "$profile/.local/"{libexec,share/opd-input}
user_install=(install -o "$uid" -g "$gid" -m 0644)
"${user_install[@]}" "$assets/kwinrc" "$assets/plasmakeyboardrc" "$profile/.config/"
"${user_install[@]}" "$assets/fcitx-profile" "$profile/.config/fcitx5/profile"
"${user_install[@]}" "$assets/physical.desktop" "$profile/.local/share/opd-input/"
"${user_install[@]}" "$assets/opd-input-switch.py" "$profile/.local/libexec/"
"${user_install[@]}" "$assets/opd-input-switch.service" "$profile/.config/systemd/user/"
link="$profile/.config/systemd/user/plasma-workspace-wayland.target.wants/opd-input-switch.service"
ln -s ../opd-input-switch.service "$link"
chown -h "$uid:$gid" "$link"
