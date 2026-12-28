#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Synthetic OPD2515 lab update. Never read a device, rootfs or firmware."""
import io
from pathlib import Path
import runpy
import subprocess
import tarfile
from unittest.mock import patch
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
    # The real update replaces the menu's overlapping firmware reservation.
    lab["LAB"]["menu_pins"].__globals__["SPLIT_BOARD"] = digest(b"file")
    for name in pins:
        (path / name).parent.mkdir(parents=True, exist_ok=True)
        (path / name).write_bytes(b"file")
        pins[name] = digest(b"file")
    pins[lab["LAB"]["BOARD"]] = digest(b"old menu tree")
    (path / entry).parent.mkdir(parents=True)
    (path / entry).write_bytes(lab["menu"](951))
    pairs[195] = {"old.efi": digest(b"old")}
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
        lab["UPDATES"][951] = (195, "synthetic", digest(archive.read_bytes()))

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
    (path / entry).write_bytes(lab["menu"](195))
    reject()
    assert not out.exists()
    (path / entry).write_bytes(lab["menu"](951))
    plan = lab["stage"](path, path, out, 951)
    board = "esp/" + lab["LAB"]["BOARD"]
    assert plan["required_sha256"][board] == [digest(b"old menu tree"), digest(b"file")]
    assert set(plan["files"]) == {board, "esp/" + entry, "esp/EFI/Armada/test.efi", "esp/EFI/Armada/test.img",
                                  "root/usr/" + prefix + "/kernel/hub.ko", "root/usr/" + prefix + "/modules.dep.bin",
                                  "root/usr/libexec/armada/opd2515-power.py", "root/" + lab["BLUETOOTH"],
                                  "root/etc/opd2515/turnip-proton.py", "root/etc/systemd/system/opd2515-turnip.path"}
    assert "root/usr/" + prefix in plan["must_be_absent"]
    assert plan["executable"] == ["root/" + lab["BLUETOOTH"]]
    assert (out / plan["executable"][0]).stat().st_mode & 0o777 == 0o755
    power = "root/usr/libexec/armada/opd2515-power.py"
    assert plan["files"][power] not in plan["required_sha256"][power]
    assert plan["required_sha256"]["esp/" + entry] == [digest(lab["menu"](195))]
    assert all(digest((out / p).read_bytes()) == d for p, d in plan["files"].items())
    reject()
    reader = runpy.run_path(str(Path(__file__).resolve().parents[1] / "scripts/inspect-armada-update.py"))
    reader["PLANS"][951] = digest((out / "plan.json").read_bytes())
    verified, sizes = reader["verify_delta"](out, 951)
    assert plan == verified and sizes["esp"] == len(lab["menu"](951)) + 10
    assert sizes["root"] > 0

    def refuse_read():
        try:
            reader["verify_delta"](out, 951)
        except ValueError:
            return
        raise AssertionError("tampered update accepted")

    image = out / "esp/EFI/Armada/test.img"
    image.write_bytes(b"modified")
    refuse_read()
    image.unlink()
    refuse_read()
    image.symlink_to(path / "test.img")
    refuse_read()
    image.unlink()
    image.write_bytes(b"img")
    (out / "extra").touch()
    refuse_read()
    (out / "extra").unlink()
    (out / "plan.json").write_bytes(b"{}")
    refuse_read()

    query = reader["probe"](plan)
    subprocess.run(["sh", "-n"], input=query, text=True, check=True)
    assert "mount -t ext4 -o ro,noload," in query and "mount -t vfat -o ro," in query
    assert query.count("umount ") == 2
    assert all(f"check_hash {name} " in query for name in plan["required_sha256"])
    assert all("esp/EFI/Armada/" + name in query for name in reader["LAB"]["RADIO"])
    assert all("test ! -e " + name in query for name in plan["must_be_absent"])

    # Run the exact configuration parser shipped in the initramfs.
    # Identity checks against block devices are outside this isolated section.
    cfg = path / "esp/EFI/Armada/ArmadaRoot.cfg"
    cfg.parent.mkdir(parents=True, exist_ok=True)
    first = "12345678-1234-1234-1234-123456789abc"
    second = "abcdefab-cdef-abcd-efab-cdefabcdefab"
    part = "PARTUUID=" + first
    fs = "ROOTUUID=" + second
    header = "OPD2515_ARMADA_ROOT_V1"
    valid = f"{header}\n{part}\n{fs}\n"
    parser = query[query.index("cfg=esp/"):query.index('grep -Fixq "PARTUUID=')]
    parser += 'printf "%s %s" "$armada_partuuid" "$armada_uuid"\n'

    def read_binding(data):
        cfg.write_bytes(data.encode())
        return subprocess.run(["sh", "-eu", "-c", parser], cwd=path, capture_output=True, text=True)

    assert read_binding(valid).stdout == f"{first} {second}"
    for bad in (f"{header}\n{fs}\n{part}\n", valid.replace(first, first.upper()),
                valid.replace(second, "00000000-0000-0000-0000-000000000000"),
                valid.replace("\n", "\r\n"), valid.rstrip(), valid + "extra\n"):
        assert read_binding(bad).returncode != 0

    # A reconnect during Android boot must not select another device or run
    # a privileged command. Only a fully booted, matching tablet is ready.
    usb = reader["COLOR"]["Device"]("adb", "fixture")
    done = subprocess.CompletedProcess([], 0, b"")
    booting = subprocess.CompletedProcess([], 0, b"OPD2515\n\n")
    ready = subprocess.CompletedProcess([], 0, b"OPD2515\r\n1\r\n")
    with patch("subprocess.run", side_effect=[done, booting, subprocess.CalledProcessError(1, []),
                                              done, ready]) as commands, patch("time.sleep"):
        reader["wait_for_usb"](usb, 10)
        assert len(commands.call_args_list) == 5
        for call in commands.call_args_list:
            argv = call.args[0]
            assert argv[:3] == ["adb", "-s", "fixture"]
            assert argv[3:] in (["wait-for-usb-device"],
                                ["shell", "getprop ro.product.model; getprop sys.boot_completed"])
    other = subprocess.CompletedProcess([], 0, b"other\n1\n")
    with patch("subprocess.run", side_effect=[done, other]):
        try:
            reader["wait_for_usb"](usb, 10)
        except ValueError:
            pass
        else:
            raise AssertionError("accepted the wrong model")
    with patch("subprocess.run", side_effect=subprocess.TimeoutExpired([], 3)), \
            patch("time.monotonic", side_effect=[0, 0, 3]):
        try:
            reader["wait_for_usb"](usb, 3)
        except TimeoutError:
            pass
        else:
            raise AssertionError("USB wait did not terminate")

    class Device:
        def text(self, command):
            assert command == query
            return self.result

    dev = Device()
    with patch.dict(reader["COLOR"], require_coloros=lambda _: None, root_partition_uuid=lambda _: None):
        dev.result = "100000\n200000\nUNMOUNTED"
        assert reader["inspect"](dev, plan, sizes) == {"esp": 102400000, "root": 204800000}
        for response in ("", "1\n1", "0\n200000\nUNMOUNTED", "100000\n0\nUNMOUNTED",
                         "modified root/etc/opd2515/turnip-proton.py", "occupied esp/EFI/Armada/test.img"):
            dev.result = response
            try:
                reader["inspect"](dev, plan, sizes)
            except ValueError:
                continue
            raise AssertionError("incomplete or conflicting preflight accepted")
print("Offline lab delta and read-only inspection checks passed")
