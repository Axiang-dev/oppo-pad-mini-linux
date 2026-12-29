#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Stage the OPD2515 additions without replacing Armada power policy."""
import hashlib
from pathlib import Path
import sys
import tempfile
import tomllib

ASSETS = Path(__file__).parent / "device-config"
# Armada 20261109.dfed5d6. All frequency decisions stay with armada-powerd.
INPUTS = {
    "usr/libexec/armada/armada-powerd": "aaabfa35b90ac325838c59118e41fb43294f197201cec1477d1429e589e30129",
    "usr/share/armada/power-profiles.conf": "c0a29659c6839ae2b5ff654d7779c7ee71f0741f0e35fa03681061801ff03301",
    "usr/bin/armada-power": "7773ae6d7b74527e1bab164dcfe0e47362c2647a5061058214a881c8d8f79689",
    "etc/steamos-manager/remotes.d/armada.toml": "6e37593a66a358c5a7cb3d6e6baa638c9c6c152525335e0129452e7725342087",
}
DEVICES = "usr/share/steamos-manager/devices"
FILES = {
    f"{DEVICES}/sm8845.toml": "sm8845.toml",
    "usr/libexec/armada/opd2515-power.py": "opd2515-power.py",
    "usr/share/applications/opd2515-power.desktop": "opd2515-power.desktop",
}


def checked(root, name):
    path = root / name
    if path.resolve() != path or not path.is_file():
        raise ValueError(f"missing or redirected Armada input: {name}")
    return path


def stage(root):
    root = root.resolve(strict=True)
    if root.samefile("/") or "ID=armada" not in checked(root, "usr/lib/os-release").read_text().splitlines():
        raise ValueError("expected an offline Armada rootfs")
    checked(root, "usr/bin/kdialog")
    for name, digest in INPUTS.items():
        if hashlib.sha256(checked(root, name).read_bytes()).hexdigest() != digest:
            raise ValueError(f"review changed upstream power input: {name}")
    for path in (root / DEVICES).glob("*.toml"):
        if path.name == "sm8845.toml":
            continue
        data = tomllib.loads(checked(root, path.relative_to(root)).read_text())
        if any(entry.get("dt", {}).get("compatible") == "oppo,opd2515"
               for entry in data.get("device", [])):
            raise ValueError("existing OPD2515 entry in " + path.name)

    pending = []
    for name, asset in FILES.items():
        path = root / name
        data = (ASSETS / asset).read_bytes()
        if not path.parent.is_dir() or path.resolve() != path or path.is_symlink():
            raise ValueError(f"unsafe or missing target directory: {name}")
        if path.exists():
            if not path.is_file() or path.read_bytes() != data:
                raise ValueError(f"refusing to replace {name}")
        else:
            pending.append((path, data))
    for path, data in pending:
        out = tempfile.NamedTemporaryFile(dir=path.parent, delete=False)
        tmp = Path(out.name)
        try:
            with out:
                out.write(data)
            # Close before publishing. A failed close must not expose a
            # partial target, and Windows cannot unlink the open file.
            tmp.chmod(0o644)
            path.hardlink_to(tmp)
        finally:
            tmp.unlink(missing_ok=True)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Usage: stage-opd2515-performance.py OFFLINE_ROOT")
    stage(Path(sys.argv[1]))
