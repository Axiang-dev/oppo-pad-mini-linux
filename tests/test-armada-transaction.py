#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Synthetic offline update, fault injection and rollback. No device inputs."""
import fcntl
import hashlib
import json
import os
from pathlib import Path
import runpy
import stat
import tempfile
import unittest
from unittest.mock import patch

TX = runpy.run_path(str(Path(__file__).resolve().parents[1] / "scripts/transaction-armada-update.py"))
transaction = TX["transaction"]
EFI, MENU = TX["EFI"], TX["MENU"]
BOARD = "esp/" + TX["LAB"]["BOARD"]
OLD_INDEX = TX["SOURCE_MODULES"][195] + "/modules.dep.bin"
TREE = "root/usr/lib/modules/fixture"
MODULE = TREE + "/kernel/hub.ko"
IMAGE = EFI + "NativeTest951.img"
HELPER = "root/usr/libexec/armada/opd2515-gamescope"
SESSION = TX["SESSION"]
GAME = "root/var/home/armada/Steam/game"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def put(base, name, data):
    file = base / name
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_bytes(data)


def snapshot(base):
    result = {}
    for path in base.rglob("*"):
        info = path.lstat()
        data = path.read_bytes() if stat.S_ISREG(info.st_mode) else None
        result[path.relative_to(base)] = (info.st_mode, info.st_uid, info.st_gid, data)
    return result


class OfflineUpdate(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name).resolve()
        self.work, self.delta = self.base / "work", self.base / "delta"
        self.saved = self.work / TX["BACKUP"]
        self.work.mkdir(0o700)
        self.delta.mkdir(0o700)
        lab = TX["LAB"]
        menu = TX["STAGE"]["menu"]
        pins = {name: sha(b"manager") for name in lab["PIN"]}
        pair = {"NativeTest951.efi": b"new loader", "NativeTest951.img": b"new kernel"}
        stubs = patch.dict(lab, menu_pins=lambda _: pins, BASE={"NativeRadio.dtb": sha(b"radio")},
                           PAIRS={951: {key: sha(data) for key, data in pair.items()}})
        stubs.start()
        self.addCleanup(stubs.stop)
        targets = patch.dict(TX["STAGE"]["UPDATES"], {951: (195, "fixture", "")})
        targets.start()
        self.addCleanup(targets.stop)
        desktop = {"root/" + n for n in TX["STAGE"]["DESKTOP"]}
        old = {**{n: b"desktop" for n in desktop}, BOARD: b"manager", MENU: menu(195),
               EFI + "NativeTest195.efi": b"old loader", EFI + "NativeTest195.img": b"old kernel"}
        cfg = (b"OPD2515_ARMADA_ROOT_V1\nPARTUUID=11111111-1111-1111-1111-111111111111\n"
               b"ROOTUUID=22222222-2222-2222-2222-222222222222\n")
        self.keep = {EFI + "ArmadaRoot.cfg": cfg, EFI + "NativeRadio.dtb": b"radio",
                     OLD_INDEX: b"old modules", "root/usr/lib/os-release": b"ID=armada\n",
                     "esp/EFI/UniXNU/boot.efi": b"other OS", "esp/loader/loader.conf": b"default",
                     GAME: b"saved game", "root/usr/bin/owner-app": b"installed package",
                     "root/usr/lib/firmware/board": b"calibration", "root/etc/opd2515/bt": b"device data"}
        self.keep.update({EFI + n: bytes(lo) for n, (lo, _) in lab["RADIO"].items()})
        self.keep.update({EFI + n: old[EFI + n] for n in ("NativeTest195.efi", "NativeTest195.img")})
        for name, content in {**{"esp/" + n: b"manager" for n in pins}, **old, **self.keep}.items():
            put(self.work, name, content)
        (self.work / BOARD).chmod(0o600)
        self.payload = {**{n: b"new desktop" for n in desktop}, MENU: menu(951), BOARD: b"new tree",
                        TREE + "/modules.dep.bin": b"new index", MODULE: b"driver",
                        **{EFI + n: data for n, data in pair.items()}, SESSION: b"session", HELPER: b"helper"}
        for name, content in self.payload.items():
            put(self.delta, name, content)
        self.plan = {"from": 195, "to": 951, "release": "fixture",
                     "files": {n: sha(data) for n, data in self.payload.items()},
                     "required_sha256": {n: [sha(data)] for n, data in old.items()},
                     "must_be_absent": [TREE, SESSION, HELPER, *(EFI + n for n in pair)],
                     "executable": ["root/" + TX["STAGE"]["BLUETOOTH"], HELPER]}
        self.plan["required_sha256"][BOARD].append(sha(self.payload[BOARD]))
        self.pin()

    def pin(self):
        raw = json.dumps(self.plan, sort_keys=True).encode()
        (self.delta / "plan.json").write_bytes(raw)
        TX["INSPECT"]["PLANS"][951] = sha(raw)

    def apply(self):
        return transaction("apply", self.work, 951, self.delta)

    def rollback(self):
        return transaction("rollback", self.work, 951)

    def reject(self, action=None):
        before = snapshot(self.work)
        with self.assertRaises((ValueError, OSError)):
            (action or self.apply)()
        self.assertEqual(snapshot(self.work), before)

    def test_check_apply_and_independent_rollback(self):
        before = snapshot(self.work)
        self.assertEqual(transaction("check", self.work, 951, self.delta), len(self.payload))
        self.assertEqual(snapshot(self.work), before)
        with patch("os.replace", wraps=os.replace) as changes:
            self.assertEqual(self.apply(), len(self.payload))
        self.assertEqual(changes.call_args_list[-1].args[1], self.work / MENU)
        for name, content in self.payload.items():
            self.assertEqual((self.work / name).read_bytes(), content)
            mode = 0o755 if name in self.plan["executable"] else 0o644
            self.assertEqual(stat.S_IMODE((self.work / name).stat().st_mode), mode)
        for name, content in self.keep.items():
            self.assertEqual((self.work / name).read_bytes(), content)
            self.assertFalse((self.saved / "old" / name).exists())
        self.assertEqual(stat.S_IMODE(self.saved.stat().st_mode), 0o700)
        self.reject()
        self.delta.rename(self.base / "away")
        with patch("os.replace", wraps=os.replace) as changes:
            self.rollback()
        self.assertEqual(changes.call_args_list[0].args[1], self.work / MENU)
        self.assertEqual(snapshot(self.work), before)
        self.reject(self.rollback)

    def test_existing_directories_and_changes_outside_plan_survive(self):
        first, second = [self.work / n for n in TX["SESSION_DIRS"]]
        first.mkdir()
        (self.work / BOARD).write_bytes(self.payload[BOARD])
        before = snapshot(self.work)
        self.apply()
        self.rollback()
        self.assertEqual(snapshot(self.work), before)
        self.apply()
        (second / "owner.conf").write_bytes(b"local preference")
        (self.work / GAME).write_bytes(b"new save")
        self.rollback()
        self.assertEqual((second / "owner.conf").read_bytes(), b"local preference")
        self.assertEqual((self.work / GAME).read_bytes(), b"new save")

    def test_display_control_is_menu_only_and_checks_197_modules(self):
        lab = TX["LAB"]
        lab["PAIRS"][198] = lab["PAIRS"][951]
        self.plan["from"], self.plan["to"] = 197, 198
        with self.assertRaises(ValueError):
            TX["Update"](self.work, self.plan)  # #198 cannot overwrite desktop files or DTB.
        for name in list(self.plan["files"]):
            if name == BOARD or (name.startswith("root/") and not name.startswith(TREE + "/")):
                self.plan["files"].pop(name)
                if name in (HELPER, SESSION):
                    self.plan["must_be_absent"].remove(name)
                    put(self.work, name, b"existing")
                    self.plan["required_sha256"][name] = [sha(b"existing")]
        self.plan["executable"] = []
        update = TX["Update"](self.work, self.plan)
        self.assertEqual(update.replace, {MENU})
        with self.assertRaises((OSError, ValueError)):
            update.preflight()
        put(self.work, TX["SOURCE_MODULES"][197] + "/modules.dep.bin", b"index")
        update.preflight()
        lab["PAIRS"][199] = lab["PAIRS"][951]
        for previous, target in ((197, 199), (198, 198), (195, 199), (198, 951), (195, 999)):
            with self.assertRaises(ValueError):
                TX["Update"](self.work, {**self.plan, "from": previous, "to": target})
        # Require the immediate predecessor's index even with older modules present.
        self.plan["from"], self.plan["to"] = 198, 199
        update = TX["Update"](self.work, self.plan)
        self.assertEqual(update.replace, {MENU})
        with self.assertRaises((OSError, ValueError)):
            update.preflight()
        put(self.work, TX["SOURCE_MODULES"][198] + "/modules.dep.bin", b"index")
        update.preflight()
        lab["PAIRS"][200] = lab["PAIRS"][951]
        config = "root/" + TX["STAGE"]["MESA_CONF"]
        self.plan["to"] = 200
        with self.assertRaisesRegex(ValueError, "incomplete"):
            TX["Update"](self.work, self.plan)
        self.plan["files"].update({SESSION: sha(b"new session"), config: sha(b"loader")})
        self.plan["must_be_absent"].append(config)
        update = TX["Update"](self.work, self.plan)
        self.assertEqual(update.replace, {MENU, SESSION})
        (self.work / config).parent.mkdir()
        update.preflight()
        put(self.work, config, b"custom")
        with self.assertRaises(ValueError):
            update.preflight()
        (self.work / config).unlink()
        put(self.work, SESSION, b"owner configuration")
        with self.assertRaises(ValueError):
            update.preflight()
        put(self.work, SESSION, b"existing")
        update.preflight()
        (self.work / HELPER).write_bytes(b"local override")
        with self.assertRaises(ValueError):
            update.preflight()

    def test_previous_plan_without_gamescope_leaves_local_session_alone(self):
        for name in (HELPER, SESSION):
            self.plan["files"].pop(name)
            self.plan["must_be_absent"].remove(name)
            (self.delta / name).unlink()
            put(self.work, name, b"owner override")
        self.plan["executable"].remove(HELPER)
        self.pin()
        before = snapshot(self.work)
        self.apply()
        self.assertEqual((self.work / SESSION).read_bytes(), b"owner override")
        self.rollback()
        self.assertEqual(snapshot(self.work), before)

    def test_reject_aliases_in_optional_session_parents(self):
        external = self.base / "external"
        external.mkdir()
        for name in TX["SESSION_DIRS"]:
            path = self.work / name
            path.symlink_to(external)
            self.reject()
            self.assertEqual(list(external.iterdir()), [])
            path.unlink()
            path.mkdir()

    def test_automatic_restore_on_write_and_readback_failure(self):
        replace = os.replace
        for failure in (TREE, MENU, MODULE, "after menu"):
            def inject(src, dest):
                if "new" in src.parts and dest == self.work / failure:
                    raise OSError("injected rename failure")
                replace(src, dest)
                if failure == MODULE and dest == self.work / TREE:
                    (self.work / MODULE).write_bytes(b"damaged")
                if failure == "after menu" and "new" in src.parts and dest == self.work / MENU:
                    (self.work / MENU).write_bytes(b"damaged")

            with self.subTest(failure=failure), patch("os.replace", side_effect=inject) as changes:
                self.reject()
                self.assertTrue(changes.called)
                if failure == MODULE:
                    self.assertFalse(any(call.args[1] == self.work / MENU for call in changes.call_args_list))

    def test_persistent_menu_failure_preserves_originals(self):
        # Corrupt both the final write and the automatic recovery write.
        # The original must remain available for manual recovery.
        replace = os.replace
        old = (self.work / MENU).read_bytes()

        def persist(src, dest):
            replace(src, dest)
            if dest == self.work / MENU:
                dest.write_bytes(b"damaged")

        with patch("os.replace", side_effect=persist):
            with self.assertRaises((ValueError, OSError)):
                self.apply()
        self.assertEqual((self.saved / "old" / MENU).read_bytes(), old)
        self.assertEqual((self.work / GAME).read_bytes(), self.keep[GAME])
        self.reject(self.apply)

    def test_preflight_conflicts_and_package_damage(self):
        for path in (self.work / MENU, self.work / (EFI + "NativeTest195.img"),
                     self.work / (EFI + "ArmadaRoot.cfg"), self.work / (EFI + "Radio-qupv3fw.elf"),
                     self.work / OLD_INDEX, self.work / "root/usr/lib/os-release",
                     self.delta / "plan.json", self.delta / MODULE):
            old = path.read_bytes()
            with self.subTest(name=path.name):
                path.write_bytes(b"")
                self.reject()
                path.write_bytes(old)
        with patch("shutil.disk_usage") as usage:
            usage.return_value.free = 0
            self.reject()
        for path in (IMAGE, IMAGE.lower().replace("efi/armada", "EFI/Armada"), TREE, SESSION, HELPER):
            with self.subTest(occupied=path):
                put(self.work, path, b"owner file")
                self.reject()
                (self.work / path).unlink()

    def test_even_a_pinned_plan_cannot_overwrite_game_data(self):
        self.plan["files"][GAME] = sha(b"wrong")
        self.plan["required_sha256"][GAME] = [sha(self.keep[GAME])]
        put(self.delta, GAME, b"wrong")
        self.pin()
        self.reject()

    def test_links_mounts_and_exclusive_workspace(self):
        with patch.dict(transaction.__globals__, mounts=lambda: [self.work / "root/var"]):
            self.reject()
        with patch.dict(transaction.__globals__, mounts=lambda: [self.delta]):
            self.reject()
        self.work.chmod(0o755)
        self.reject()
        self.work.chmod(0o700)
        fd = os.open(self.work, os.O_DIRECTORY)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX)
            self.reject()
        finally:
            os.close(fd)
        for path in (self.delta / IMAGE, self.work / MENU):
            link = self.base / "hardlink"
            link.hardlink_to(path)
            self.reject()
            link.unlink()
        self.saved.symlink_to(self.base / "absent")
        self.reject()
        self.saved.unlink()
        outside = self.base / "outside"
        (self.work / "root/usr").rename(outside)
        (self.work / "root/usr").symlink_to(outside)
        untouched = snapshot(outside)
        self.reject()
        self.assertEqual(snapshot(outside), untouched)

    def test_revert_refuses_drift_before_touching_menu(self):
        self.apply()
        self.reject(lambda: transaction("rollback", self.work, 196))
        for path in (self.saved / "plan.json", self.saved / "record.json", self.saved / "old" / BOARD,
                     self.work / MODULE, self.work / HELPER, self.work / (EFI + "NativeTest195.efi")):
            with self.subTest(drift=path.name):
                data = path.read_bytes()
                path.write_bytes(b"modified")
                self.reject(self.rollback)
                path.write_bytes(data)
        for directory in (self.work / TREE, self.saved):
            extra = directory / "owner-file"
            extra.write_bytes(b"keep")
            self.reject(self.rollback)
            extra.unlink()
        (self.work / MODULE).unlink()
        (self.work / MODULE).symlink_to(self.delta / MODULE)
        self.reject(self.rollback)


if __name__ == "__main__":
    unittest.main()
