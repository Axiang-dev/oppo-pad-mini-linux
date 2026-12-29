#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Rehearse a pinned OPD2515 update on two private Linux directory copies."""
import argparse
import errno
import hashlib
import json
import os
from pathlib import Path
import re
import runpy
import shutil
import stat
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
STAGE = runpy.run_path(str(HERE / "stage-armada-update.py"))
INSPECT = STAGE["INSPECT"]
LAB = INSPECT["LAB"]
READER = HERE.parent / "armada/early-boot/sources/bin/read-armada-root-config"
MENU = "esp/" + LAB["ENTRY"]
EFI = "esp/EFI/Armada/"
SOURCE_MODULES = INSPECT["SOURCE_MODULES"]
SESSION = "root/" + STAGE["SESSION"]
SESSION_DIRS = [str(Path(SESSION).parent.parent), str(Path(SESSION).parent)]
BACKUP = ".armada-rollback"


def mounts():
    # st_dev and ismount() alone miss bind mounts on the same filesystem.
    for line in Path("/proc/self/mountinfo").read_bytes().splitlines():
        raw = re.sub(rb"\\([0-7]{3})", lambda m: bytes([int(m[1], 8)]), line.split()[4])
        yield Path(os.fsdecode(raw))


def private(path):
    path = path.absolute()
    if path == Path("/") or path.resolve(strict=True) != path:
        raise ValueError("expected a direct path to a private directory copy")
    info = path.lstat()
    if (not stat.S_ISDIR(info.st_mode) or info.st_uid != os.geteuid()
            or stat.S_IMODE(info.st_mode) != 0o700):
        raise ValueError("expected a directory owned by this user, mode 0700")
    if any(m.is_relative_to(path) for m in mounts()):
        raise ValueError("a private directory cannot be or contain a mount point")
    return path


def local(base, name, *, directory=False, optional=False):
    """Walk only managed paths. Other parts of an OS copy can contain links."""
    path = base
    parts = Path(name).parts
    for index, part in enumerate(parts):
        if part in ("/", "//", ".."):
            raise ValueError("path outside copy")
        if parts[0] == "esp" and any(p.name != part and p.name.casefold() == part.casefold()
                                      for p in path.iterdir()):
            raise ValueError(f"ambiguous EFI path {name}")
        path /= part
        try:
            info = path.lstat()
        except FileNotFoundError:
            if optional:
                return None
            raise
        if directory or index < len(parts) - 1:
            if not stat.S_ISDIR(info.st_mode):
                raise ValueError(f"linked or invalid directory in {name}")
        elif not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
            raise ValueError(f"linked or non-regular file {name}")
    return path


def inventory(base, expected=None):
    # Used only on the package, rollback area and newly added module tree.
    # Never recursively enumerate the owner's rootfs or EFI volume.
    found = set()

    def visit(folder):
        for path in folder.iterdir():
            info = path.lstat()
            if stat.S_ISDIR(info.st_mode):
                visit(path)
            elif not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
                raise ValueError(f"unsafe object in {base.name}")
            found.add(path.relative_to(base))

    visit(base)
    if expected is not None:
        wanted = {Path(name) for name in expected}
        wanted |= {d for p in wanted for d in p.parents if d != Path(".")}
        if found != wanted:
            raise ValueError(f"unexpected contents in {base.name}")


def identity(work, previous):
    if b"ID=armada" not in local(work, "root/usr/lib/os-release").read_bytes().splitlines():
        raise ValueError("not an ArmadaOS copy")
    if not local(work, SOURCE_MODULES[previous] + "/modules.dep.bin").stat().st_size:
        raise ValueError("missing previous module index")
    cfg = local(work, EFI + "ArmadaRoot.cfg")
    # Reuse the boot parser. There are no block devices to compare UUIDs with.
    script = 'bb=command; . "$1"; read_armada_root_config "$2"'
    if subprocess.run(["/bin/sh", "-c", script, "sh", READER, cfg],
                      env={"PATH": "/usr/bin:/bin"}).returncode:
        raise ValueError("invalid ArmadaRoot.cfg")
    for name, (minimum, maximum) in LAB["RADIO"].items():
        if not minimum <= local(work, EFI + name).stat().st_size <= maximum:
            raise ValueError(f"invalid firmware size for {name}")


def metadata(path, allowed):
    info = path.stat()
    with path.open("rb") as src:
        sha = hashlib.file_digest(src, "sha256").hexdigest()
    if sha not in allowed:
        raise ValueError(f"modified {path.name}")
    return [sha, stat.S_IMODE(info.st_mode), info.st_uid, info.st_gid]


def copy_file(source, target, owner, mode):
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, target)
    info = target.stat()
    if (info.st_uid, info.st_gid) != (owner.st_uid, owner.st_gid):
        os.chown(target, owner.st_uid, owner.st_gid)
    if mode is None:
        shutil.copystat(source, target)
    else:
        target.chmod(mode)


class Update:
    def __init__(self, work, plan):
        # Only explicitly pinned source versions may use each candidate.
        source = plan["from"]
        expected = STAGE["UPDATES"].get(plan["to"])
        if source not in SOURCE_MODULES or expected is None or source != expected[0]:
            raise ValueError("unsupported source version")
        self.work = work
        self.backup = work / BACKUP
        self.plan = plan
        self.tree = "root/usr/lib/modules/" + plan["release"]
        self.files = set(plan["files"])
        self.modules = {n for n in self.files if n.startswith(self.tree + "/")}
        self.replace = self.files.intersection(plan["required_sha256"])
        self.add = set(plan["must_be_absent"])
        # A newly pinned release must still stay within these installation paths.
        replaceable = {MENU, "esp/" + LAB["BOARD"]} | {"root/" + n for n in STAGE["DESKTOP"]}
        pair = {EFI + n for n in LAB["PAIRS"][plan["to"]]}
        additions = pair | {self.tree, SESSION, "root/" + STAGE["GAMESCOPE"]}
        if source in (197, 198):
            # The control changes only the pair, menu target and a private module tree.
            replaceable = {MENU}
            additions = pair | {self.tree}
            if plan["to"] == 200:
                replaceable.add(SESSION)
                additions.add("root/" + STAGE["MESA_CONF"])
                if self.replace != replaceable or self.add != additions or plan["executable"]:
                    raise ValueError("incomplete or unexpected #200 desktop changes")
        if (not self.replace <= replaceable or MENU not in self.replace
                or not (pair | {self.tree}) <= self.add <= additions
                or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9.+_-]*", plan["release"])
                or self.tree + "/modules.dep.bin" not in self.modules
                or self.files != self.replace | self.modules | (self.add - {self.tree})
                or not set(plan["executable"]) <= self.files
                or any(Path(n).as_posix() != n or ".." in Path(n).parts for n in self.files)):
            raise ValueError("unsafe update destinations")
        self.order = sorted((self.add | self.replace) - {MENU}) + [MENU]

    def base(self):
        identity(self.work, self.plan["from"])
        pins = {"esp/" + p: [sha] for p, sha in LAB["menu_pins"](self.plan["from"]).items()}
        pins.update({EFI + p: [sha] for p, sha in LAB["BASE"].items()})
        pins.update(self.plan["required_sha256"])
        for name in pins.keys() - self.replace:
            metadata(local(self.work, name), pins[name])

    def originals(self, folder):
        return {n: metadata(local(folder, n), self.plan["required_sha256"][n]) for n in self.replace}

    def preflight(self, size=None):
        if os.path.lexists(self.backup):
            raise ValueError("rollback area already exists")
        self.base()
        old = self.originals(self.work)
        created = []
        if SESSION in self.add:
            local(self.work, "root/etc", directory=True)
            created = [d for d in SESSION_DIRS if local(self.work, d, directory=True, optional=True) is None]
        for name in self.add:
            if name != SESSION:
                local(self.work, str(Path(name).parent), directory=True)
            if local(self.work, name, directory=name == self.tree, optional=True) is not None:
                raise ValueError(f"occupied {name}")
        # Stage a second copy of the small originals before publication, so
        # automatic recovery needs no extra payload space after a write fails.
        if size is not None and shutil.disk_usage(self.work).free < size + 2 * sum(
                (self.work / n).stat().st_size for n in old):
            raise ValueError("insufficient space for staged files and rollback")
        return {"old": old, "created": created}

    def mode(self, name):
        return 0o755 if name in self.plan["executable"] else 0o644

    def verify_new(self, folder, names):
        if self.modules.intersection(names):
            inventory(local(folder, self.tree, directory=True),
                      [n.removeprefix(self.tree + "/") for n in self.modules])
        for name in names:
            path = local(folder, name)
            LAB["verify"](path, self.plan["files"][name])
            if stat.S_IMODE(path.stat().st_mode) != self.mode(name):
                raise ValueError(f"unexpected mode for {name}")

    def validate_backup(self, saved):
        inventory(saved, {"plan.json", "record.json", "record.sha256"} | {"old/" + n for n in self.replace})
        if INSPECT["read_plan"](saved, self.plan["to"]) != self.plan:
            raise ValueError("wrong rollback plan")
        raw = (saved / "record.json").read_bytes()
        if hashlib.sha256(raw).hexdigest() != (saved / "record.sha256").read_text():
            raise ValueError("modified rollback record")
        record = json.loads(raw)
        valid = [[], SESSION_DIRS[1:], SESSION_DIRS] if SESSION in self.add else [[]]
        if (not isinstance(record, dict) or record.get("created") not in valid
                or record.get("old") != self.originals(saved / "old")):
            raise ValueError("invalid rollback originals or directory list")
        return record

    def prepare_restore(self, saved, record, temp):
        for name in self.replace:
            src = saved / "old" / name
            copy_file(src, temp / "restore" / name, src.stat(), None)
        if self.originals(temp / "restore") != record["old"]:
            raise ValueError("cannot stage rollback")
        for name in self.add:
            (temp / "removed" / name).parent.mkdir(parents=True, exist_ok=True)

    def apply(self, delta, record, temp):
        staged, saved = temp / "new", temp / "saved"
        saved.mkdir(mode=0o700)
        for name in self.files:
            owner = local(self.work, name) if name in self.replace else self.work
            copy_file(local(delta, name), staged / name, owner.stat(), self.mode(name))
        for path, _, _ in os.walk(staged / self.tree):
            os.chmod(path, 0o755)
        self.verify_new(staged, self.files)
        for name in self.replace:
            source = local(self.work, name)
            copy_file(source, saved / "old" / name, source.stat(), None)
        shutil.copyfile(delta / "plan.json", saved / "plan.json")
        raw = json.dumps(record, sort_keys=True).encode()
        (saved / "record.json").write_bytes(raw)
        (saved / "record.sha256").write_text(hashlib.sha256(raw).hexdigest())
        self.validate_backup(saved)
        self.prepare_restore(saved, record, temp)
        if self.preflight() != record:
            raise ValueError("target changed while staging")
        saved.rename(self.backup)
        try:
            for directory in record["created"]:
                (self.work / directory).mkdir()
                (self.work / directory).chmod(0o755)
            for name in self.order:
                if name == MENU:
                    self.verify_new(self.work, self.files - {MENU})
                    self.base()
                    metadata(local(self.work, MENU), [record["old"][MENU][0]])
                os.replace(staged / name, self.work / name)
            self.verify_new(self.work, {MENU})
        except BaseException:
            self.restore(record, temp, staged)
            raise

    def restore(self, record, temp, staged=None):
        # Restore the old menu before withdrawing the new boot pair. Keep the
        # independent original copies until the restored files pass readback.
        for name in reversed(self.order):
            if staged and (staged / name).exists():
                continue  # This rename did not take place.
            dest = self.work / name
            if name in self.replace:
                os.replace(temp / "restore" / name, dest)
            elif os.path.lexists(dest):
                dest.rename(temp / "removed" / name)
        for name in reversed(record["created"]):
            try:
                (self.work / name).rmdir()
            except OSError as exc:
                if exc.errno not in (errno.ENOTEMPTY, errno.ENOENT):
                    raise
        if self.originals(self.work) != record["old"] or any(os.path.lexists(self.work / p) for p in self.add):
            raise ValueError("rollback readback failed")
        self.backup.rename(temp / "retired")


def transaction(action, workspace, candidate, delta=None):
    if sys.platform != "linux":
        raise ValueError("only private Linux directory copies are supported")
    import fcntl
    work = private(workspace)
    fd = os.open(work, os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if action == "rollback":
            if delta is not None:
                raise ValueError("rollback takes no update package")
            saved = private(work / BACKUP)
            update = Update(work, INSPECT["read_plan"](saved, candidate))
            record = update.validate_backup(saved)
            update.base()
            update.verify_new(work, update.files)
            with tempfile.TemporaryDirectory(dir=work) as temp:
                update.prepare_restore(saved, record, Path(temp))
                update.restore(record, Path(temp))
        else:
            if action not in ("check", "apply") or delta is None:
                raise ValueError("check and apply require --delta")
            delta = private(delta)
            if delta.is_relative_to(work) or work.is_relative_to(delta):
                raise ValueError("update and workspace must be separate")
            inventory(delta)
            plan, sizes = INSPECT["verify_delta"](delta, candidate)
            update = Update(work, plan)
            record = update.preflight(sum(sizes.values()))
            if action == "apply":
                with tempfile.TemporaryDirectory(dir=work) as temp:
                    update.apply(delta, record, Path(temp))
        return len(update.files)
    finally:
        os.close(fd)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("check", "apply", "rollback"))
    parser.add_argument("--workspace", type=Path, required=True)
    parser.add_argument("--candidate", type=int, choices=sorted(INSPECT["PLANS"]), required=True)
    parser.add_argument("--delta", type=Path)
    args = parser.parse_args()
    try:
        count = transaction(**vars(args))
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print(f"Offline {args.action} passed for #{args.candidate} ({count} files).")
