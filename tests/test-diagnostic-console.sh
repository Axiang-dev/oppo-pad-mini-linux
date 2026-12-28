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
        grep -qx 'KillSignal=SIGHUP' "$units/$unit"
        # Run Fedora's sh equivalent on a private pseudo-terminal. No USB required.
        python3 - "$units/$unit" <<'PY'
import os
import pathlib
import pty
import select
import signal
import sys
import time

unit = pathlib.Path(sys.argv[1]).read_text().splitlines()
stop = next(line.split("=", 1)[1] for line in unit if line.startswith("KillSignal="))
pid, fd = pty.fork()
if not pid:
    os.execve("/bin/bash", ["/bin/sh", "-i"],
              {"PATH": os.defpath, "HOME": "/nonexistent", "PS1": "WAITING$ "})
try:
    os.write(fd, b"echo READY_$((10+3))\n")
    output = b""
    deadline = time.monotonic() + 5
    # Sending HUP during the echo builtin can race the return to readline.
    # This test models a console waiting for input, so require its next prompt.
    while b"READY_13\r\nWAITING$ " not in output:
        if not select.select([fd], [], [], max(0, deadline - time.monotonic()))[0]:
            raise TimeoutError("interactive shell did not start")
        output += os.read(fd, 4096)
    os.kill(pid, getattr(signal, stop))
    deadline = time.monotonic() + 3
    while not os.waitpid(pid, os.WNOHANG)[0]:
        if time.monotonic() >= deadline:
            raise TimeoutError("interactive shell ignored the service stop signal")
        time.sleep(.02)
    pid = 0
finally:
    os.close(fd)
    if pid:
        os.kill(pid, signal.SIGKILL)
        os.waitpid(pid, 0)
PY
        grep -Fxq "ExecStartPost=-/usr/bin/systemctl --no-block try-restart $unit" "$hook"
        SYSTEMD_UNIT_PATH="$units:" systemd-analyze verify "$units/$unit" systemd-suspend.service
    fi
done
echo 'Public mask, diagnostic shell shutdown and resume rule passed'
