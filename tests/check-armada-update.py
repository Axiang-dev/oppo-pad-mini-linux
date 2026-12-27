#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Synthetic OPD2515 lab update. Never read a device, rootfs or firmware."""
import io
from pathlib import Path
import runpy
import tarfile
import tempfile

lab = runpy.run_path(str(Path(__file__).resolve().parents[1] / "scripts/stage-armada-update.py"))
pairs = lab["LAB"]["PAIRS"]
digest = lab["digest"]
entry = lab["ENTRY"]
with tempfile.TemporaryDirectory() as tmp:
    path = Path(tmp)
    out = path / "out"
    archive = path / "kernel-modules.tar.xz"
    prefix = "lib/modules/synthetic"
    pins = lab["LAB"]["PIN"]
    for name in pins:
        (path / name).parent.mkdir(parents=True, exist_ok=True)
        (path / name).write_bytes(b"file")
        pins[name] = digest(b"file")
    (path / entry).parent.mkdir(parents=True)
    (path / entry).write_bytes(lab["menu"](951))
    pairs[950] = {"old.efi": digest(b"old")}
    pairs[951] = {"test.efi": digest(b"efi"), "test.img": digest(b"img")}
    (path / "test.efi").write_bytes(b"efi")
    (path / "test.img").write_bytes(b"img")

    def package(extra=None, kind=tarfile.REGTYPE):
        with tarfile.open(archive, "w:xz") as tar:
            for name in (prefix + "/modules.dep.bin", prefix + "/kernel/hub.ko", extra):
                if name:
                    member = tarfile.TarInfo(name)
                    member.size = 1
                    if name == extra:
                        member.type = kind
                    tar.addfile(member, io.BytesIO(b"x"))
        lab["UPDATES"][951] = (950, "synthetic", digest(archive.read_bytes()))

    def reject():
        try:
            lab["stage"](path, path, out, 951)
        except (ValueError, FileExistsError):
            return
        raise AssertionError("unsafe update accepted")

    package(prefix + "/../wrong.ko")
    reject()
    package(prefix + "/link", tarfile.SYMTYPE)
    reject()
    package("lib/modules/old/foo.ko")
    reject()
    package()
    archive.write_bytes(b"corrupt")
    reject()
    package()
    (path / "test.img").write_bytes(b"wrong")
    reject()
    (path / "test.img").write_bytes(b"img")
    (path / entry).write_bytes(lab["menu"](950))
    reject()
    assert not out.exists()
    (path / entry).write_bytes(lab["menu"](951))
    plan = lab["stage"](path, path, out, 951)
    assert set(plan["files"]) == {"esp/" + entry, "esp/EFI/Armada/test.efi", "esp/EFI/Armada/test.img",
                                  "root/usr/" + prefix + "/kernel/hub.ko", "root/usr/" + prefix + "/modules.dep.bin",
                                  "root/etc/opd2515/turnip-proton.py", "root/etc/systemd/system/opd2515-turnip.path"}
    assert "root/usr/" + prefix in plan["must_be_absent"]
    assert plan["required_sha256"]["esp/" + entry] == [digest(lab["menu"](950))]
    assert all(digest((out / p).read_bytes()) == d for p, d in plan["files"].items())
    reject()
print("Offline lab delta checks passed")
