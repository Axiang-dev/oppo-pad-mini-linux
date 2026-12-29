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
assert lab["UPDATES"][197][:2] == (195, "7.4.0-rc1-opd2515-maint13")
reader = lab["INSPECT"]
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
    (path / entry).write_bytes(lab["menu"](197))
    pairs[195] = {"old.efi": digest(b"old")}
    pairs[197] = {"test.efi": digest(b"efi"), "test.img": digest(b"img")}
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
        lab["UPDATES"][197] = (195, "synthetic", digest(archive.read_bytes()))

    def reject():
        try:
            lab["stage"](path, path, out, 197)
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
    # Even a valid module archive and EFI pair cannot authorize changing #196.
    (path / entry).write_bytes(lab["menu"](196))
    with patch.dict(lab["UPDATES"], {196: lab["UPDATES"][197]}), patch.dict(pairs, {196: pairs[197]}):
        try:
            lab["stage"](path, path, out, 196)
        except ValueError as exc:
            assert "archived #196" in str(exc)
        else:
            raise AssertionError("published a new manifest under an archived number")
    assert not out.exists()
    (path / entry).write_bytes(lab["menu"](197))
    # The synthetic module set cannot replace an actual pinned update plan.
    reject()
    assert not out.exists()

    def synthetic_stage(target, candidate):
        expected = {
            200: "8ec07a50204047393740450c07be8301c99cbe503f7866de1a6208bfb5259ee9",
            197: "5f3e1e910b0a5563b36a3392236390432dce1a04e890a7c00b5b85748286f528",
            198: "dac8d8bfad24070d2309b0f73c74028a87cb89b0f28c8960ee03eab63349fdce",
            199: "cf1fc9de282d6764961387e4dcb860be9b292f3745ca47379da3cba604234655",
        }
        with patch.dict(reader["PLANS"], {candidate: expected[candidate]}):
            return lab["stage"](path, path, target, candidate)

    plan = synthetic_stage(out, 197)
    board = "esp/" + lab["LAB"]["BOARD"]
    gamescope = "root/usr/libexec/armada/opd2515-gamescope"
    session = "root/etc/gamescope-session-plus/sessions.d/steam"
    assert plan["required_sha256"][board] == [digest(b"old menu tree"), digest(b"file")]
    assert set(plan["files"]) == {board, "esp/" + entry, "esp/EFI/Armada/test.efi", "esp/EFI/Armada/test.img",
                                  "root/usr/" + prefix + "/kernel/hub.ko", "root/usr/" + prefix + "/modules.dep.bin",
                                  "root/usr/libexec/armada/opd2515-power.py", "root/" + lab["BLUETOOTH"],
                                  "root/etc/opd2515/turnip-proton.py", "root/etc/systemd/system/opd2515-turnip.path",
                                  gamescope, session}
    assert set(plan["must_be_absent"]) == {"root/usr/" + prefix, gamescope, session,
                                           "esp/EFI/Armada/test.efi", "esp/EFI/Armada/test.img"}
    assert plan["executable"] == ["root/" + lab["BLUETOOTH"], gamescope]
    assert all((out / name).stat().st_mode & 0o777 == 0o755 for name in plan["executable"])
    assert (out / session).stat().st_mode & 0o777 == 0o644
    config = lab["REPO"] / "armada/device-config"
    assert (out / gamescope).read_bytes() == (config / "opd2515-gamescope").read_bytes()
    assert digest((out / session).read_bytes()) == "162a6cc50f05387b14a94fb0fb77fadb1af083e8c087f35d71566f43cb573e4d"
    with patch.dict(lab["session_197"].__globals__, {"REPO": path}):
        old = path / "armada/archive/197/opd2515-gamescope-session"
        old.parent.mkdir(parents=True)
        old.write_bytes(b"changed")
        try:
            lab["session_197"]()
        except ValueError as exc:
            assert "archived #197 Gamescope" in str(exc)
        else:
            raise AssertionError("modified historic session accepted")
    power = "root/usr/libexec/armada/opd2515-power.py"
    assert plan["files"][power] not in plan["required_sha256"][power]
    assert plan["required_sha256"]["esp/" + entry] == [digest(lab["menu"](195))]
    assert all(digest((out / p).read_bytes()) == d for p, d in plan["files"].items())
    reject()
    reader["PLANS"][197] = digest((out / "plan.json").read_bytes())
    verified, sizes = reader["verify_delta"](out, 197)
    assert plan == verified and sizes["esp"] == len(lab["menu"](197)) + 10
    assert sizes["root"] > 0

    # The display comparison must preserve every #197 desktop input and DTB.
    control = path / "control"
    (path / entry).write_bytes(lab["menu"](198))
    (path / "control.img").write_bytes(b"control")
    (path / "control.efi").write_bytes(b"loader")
    assert lab["UPDATES"][198][:2] == (197, "7.4.0-rc1-opd2515-maint14")
    pairs[198] = {"control.img": digest(b"control"), "control.efi": digest(b"loader")}
    lab["UPDATES"][198] = (197, "synthetic", digest(archive.read_bytes()))
    compare = synthetic_stage(control, 198)
    assert set(compare["files"]) == {"esp/" + entry, "esp/EFI/Armada/control.efi",
                                     "esp/EFI/Armada/control.img", "root/usr/" + prefix + "/modules.dep.bin",
                                     "root/usr/" + prefix + "/kernel/hub.ko"}
    assert compare["executable"] == []
    for name in [gamescope, session, *("root/" + f for f in lab["DESKTOP"])]:
        assert compare["required_sha256"][name] == [plan["files"][name]]
    assert compare["required_sha256"]["esp/" + entry] == [digest(lab["menu"](197))]
    assert board not in compare["files"]
    query198 = reader["probe"](compare)
    assert "maint13/modules.dep.bin" in query198 and "maint11/modules.dep.bin" not in query198
    assert "test ! -L root/etc/gamescope-session-plus/sessions.d" in query198
    subprocess.run(["sh", "-n"], input=query198, text=True, check=True)
    assert lab["UPDATES"][199][:2] == (198, "7.4.0-rc1-opd2515-maint15")
    (path / entry).write_bytes(lab["menu"](199))
    (path / "panel.efi").write_bytes(b"loader")
    (path / "panel.img").write_bytes(b"panel")
    pairs[199] = {"panel.img": digest(b"panel"), "panel.efi": digest(b"loader")}
    lab["UPDATES"][199] = (198, "synthetic", digest(archive.read_bytes()))
    timing = synthetic_stage(path / "timing", 199)
    assert timing["required_sha256"]["esp/" + entry] == [digest(lab["menu"](198))]
    assert timing["executable"] == [] and len(timing["files"]) == 5
    assert board not in timing["files"]
    for name in [gamescope, session, *("root/" + f for f in lab["DESKTOP"])]:
        assert timing["required_sha256"][name] == [plan["files"][name]]
    query199 = reader["probe"](timing)
    assert "maint14/modules.dep.bin" in query199 and "maint13/modules.dep.bin" not in query199
    subprocess.run(["sh", "-n"], input=query199, text=True, check=True)
    # #200 is a direct update from the deployed #198 even without #199.
    assert lab["UPDATES"][200][:2] == (198, "7.4.0-rc1-opd2515-maint16")
    (path / entry).write_bytes(lab["menu"](200))
    pairs[200] = pairs[199]
    lab["UPDATES"][200] = (198, "synthetic", digest(archive.read_bytes()))
    upgraded = synthetic_stage(path / "combined", 200)
    conf = "root/etc/ld.so.conf.d/00-opd2515-mesa.conf"
    assert upgraded["required_sha256"][session] == [plan["files"][session]]
    assert upgraded["files"][session] != plan["files"][session]
    assert set(upgraded["files"]) == set(timing["files"]) | {conf, session}
    assert conf in upgraded["must_be_absent"] and session not in upgraded["must_be_absent"]
    assert (path / "combined" / conf).read_bytes() == b"/run/opd2515-armada/mesa-cache\n"
    query200 = reader["probe"](upgraded)
    assert "maint14/modules.dep.bin" in query200 and "test -x root/usr/bin/ldconfig" not in query200
    assert "stat -c '%a' root/usr/bin/ldconfig" in query200 and "test ! -L root/usr/bin/ldconfig" in query200
    assert "test ! -L root/etc/ld.so.conf.d" in query200 and "test -d root/etc/ld.so.conf.d" in query200
    subprocess.run(["sh", "-n"], input=query200, text=True, check=True)
    (path / entry).write_bytes(lab["menu"](197))

    def refuse_read():
        try:
            reader["verify_delta"](out, 197)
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
    (path / "alias").hardlink_to(image)
    refuse_read()
    (path / "alias").unlink()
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
    parents = [Path(session).parent.parent, Path(session).parent]
    for parent in parents:
        assert query.index(f"test ! -L {parent} &&") < query.index(f"test ! -e {session} &&")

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
