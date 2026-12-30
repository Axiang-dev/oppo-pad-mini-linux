#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Compare OPD2515 revisions with Linux 7.4 and two Armada patch sets."""

import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

QCOM = "6a876df4686788cd39128b62d7fcbff62f39278f"
LINUX = "87b69755cfd30f028f8f8822a7f1ea88036f7d88"
BEFORE = "38f898f5bab4117c7dee112d795f2aa0b26b21ec"
AFTER = "ce823002bc324e812daa6373ff0df6693643b147"
# SHA-256 of raw series followed by the binary SHA-256 of each active patch in order.
LOCKED = "7007345219ff3cdc64fb16616cdd675f8ab2fe6a133ae22f675112b625f1f31f"  # dfed5d6
ARMADA = "bf5edf9bd9e5671f84b943feafd26048d49121139df1eb1759a10c5db2c2b82a"  # 5fe5baf
SKIP = {"0045", "1166", "1006"}
ENV = dict(os.environ, LC_ALL="C", GIT_NO_LAZY_FETCH="1", GIT_ALLOW_PROTOCOL="",
           GIT_NO_REPLACE_OBJECTS="1", GIT_OPTIONAL_LOCKS="0")


def git(repo, *args, data=None):
    return subprocess.check_output(["git", "-C", repo, *args], input=data, env=ENV)


def tree(repo, revision, *names):
    lines = git(repo, "ls-tree", "-r", "-z", revision, "--", *names)
    return {name.decode(): meta for meta, name in
            (line.split(b"\t", 1) for line in lines.split(b"\0") if line)}


def extract(repo, index, names, dest):
    """Read only the needed blobs. Missing objects in a partial clone are errors."""
    files = {}
    for name in sorted(names & index.keys()):
        mode, kind, oid = index[name].split()
        if kind != b"blob" or mode not in (b"100644", b"100755"):
            raise ValueError(f"not a regular file: {name}")
        files[name] = oid
    data = b"".join(oid + b"\n" for oid in files.values())
    stream = io.BytesIO(git(repo, "cat-file", "--batch", data=data))
    for name, oid in files.items():
        header = stream.readline().split()
        if len(header) != 3 or header[:2] != [oid, b"blob"]:
            raise ValueError(f"missing blob {oid.decode()} for {name}")
        path = dest / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(stream.read(int(header[2])))
        if stream.read(1) != b"\n":
            raise ValueError(f"incomplete blob for {name}")


def series(package, expected):
    directory = package / "patches"
    raw = (directory / "series").read_bytes()
    digest = hashlib.sha256(raw)
    patches = {}
    for line in raw.decode().splitlines():
        name = line.partition("#")[0].strip()
        if not name:
            continue
        if name in patches or Path(name).name != name or not name.endswith(".patch"):
            raise ValueError(f"unexpected series entry: {name}")
        patches[name] = (directory / name).read_bytes()
        digest.update(hashlib.sha256(patches[name]).digest())
    if digest.hexdigest() != expected:
        raise ValueError(f"unexpected Armada series or patch contents in {directory}")
    return patches


def inventory(label, patches, native):
    # Both pinned series use unquoted, space-free paths with one prefix.
    targets = set()
    overlap = 0
    for data in patches.values():
        paths = {p.decode() for p in re.findall(rb"^(?:---|\+\+\+) [^/ ]+/([^\t\n ]+)", data, re.M)}
        if not paths or any(Path(p).is_absolute() or ".." in Path(p).parts for p in paths):
            raise ValueError("unexpected patch paths")
        targets.update(paths)
        overlap += bool(paths & native)
    print(f"{label}: {len(patches)} patches, {len(targets)} paths, "
          f"{overlap} patches touch {len(native & targets)} OPD2515 paths")
    return targets


def replay(patches, dest):
    """Like Armada's build-kernel.sh, reject partial parses and fuzzy matches."""
    total = 0
    for name, data in patches.items():
        expected = len(re.findall(rb"^@@ ", data, re.M))
        result = subprocess.run(
            ["patch", "-p1", "--batch", "--forward", "-F0", "--verbose", "--no-backup-if-mismatch"],
            cwd=dest, env=ENV, input=data, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        applied = len(re.findall(rb"^Hunk #[0-9]+.*succeeded", result.stdout, re.M))
        if result.returncode or not expected or applied != expected:
            raise ValueError(f"{name}: {applied}/{expected} hunks\n{result.stdout.decode(errors='replace')}")
        total += applied
    print(f"{dest.name}: {len(patches)} patches, {total} hunks replayed")


def compare(native, local, base, other):
    parallel, redundant, conflicts = [], [], []
    for name in sorted(native):
        files = [root / name for root in (local, base, other)]
        ours, ancestor, theirs = [p.read_bytes() if p.is_file() else None for p in files]
        if theirs == ancestor:
            continue
        if ours == theirs:
            redundant.append(name)
        elif None in (ours, ancestor, theirs):
            conflicts.append(name)  # add/add or modify/delete
        else:
            merged = subprocess.run(["git", "merge-file", "-p", *files], cwd=base.parent,
                                    env=ENV, stdout=subprocess.PIPE)
            if merged.returncode == 0:
                (redundant if merged.stdout == theirs else parallel).append(name)
            elif 0 < merged.returncode <= 127 and b"<<<<<<< " in merged.stdout:
                conflicts.append(name)
            else:
                raise ValueError(f"git merge-file failed for {name}")
    print(f"{local.name} vs {other.name}: {len(parallel)} parallel, "
          f"{len(redundant)} redundant, {len(conflicts)} conflicts")
    for name in conflicts:
        print(f"  {name}")
    return conflicts


def resolve_board(local, upstream, conflicts, output):
    """Resolve just the five overlapping files after the full series."""
    rules = Path(__file__).resolve().parents[1] / "armada/compat-7.4"
    inputs = {}
    for line in (rules / "files.sha256sums").read_text().splitlines():
        name, ours, resolved = line.split()
        if (not re.fullmatch(r"drivers/[a-z0-9_/]+\.[ch]", name) or name in inputs
                or not re.fullmatch("[a-f0-9]{64}", ours) or not re.fullmatch("[a-f0-9]{64}", resolved)):
            raise ValueError("invalid conflict manifest")
        inputs[name] = ours, resolved
    if len(inputs) != 5 or set(inputs) != set(conflicts):
        raise ValueError("upstream conflict set changed, review the board patch")
    if output.exists() or output.is_symlink():
        raise FileExistsError("choose a new output directory")
    data = (rules / "opd2515-board.patch").read_bytes()
    for marker, prefix in ((b"---", b"a/"), (b"+++", b"b/")):
        names = [line[len(marker) + 1:] for line in data.splitlines() if line.startswith(marker + b" ")]
        if sorted(names) != sorted(prefix + name.encode() for name in inputs):
            raise ValueError("unexpected file in the board patch")
    with tempfile.TemporaryDirectory(dir=output.parent) as scratch:
        dest = Path(scratch) / "board"
        for name, (ours, _) in inputs.items():
            if hashlib.sha256((local / name).read_bytes()).hexdigest() != ours:
                raise ValueError(f"candidate input changed: {name}")
            (dest / name).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(upstream / name, dest / name)
        replay({"opd2515-board.patch": data}, dest)
        for name, (_, resolved) in inputs.items():
            if hashlib.sha256((dest / name).read_bytes()).hexdigest() != resolved:
                raise ValueError(f"unexpected board result: {name}")
        dest.rename(output)
    print("Verified the five resolved board sources. Kernel checkout unchanged.")


def audit(args, work):
    original = tree(args.kernel, QCOM)
    linux = tree(args.linux, LINUX)
    drift = {name for name in original.keys() | linux.keys() if original.get(name) != linux.get(name)}
    pin = Path(__file__).resolve().parents[1] / "armada/opd2515-candidate-kernel.json"
    current = json.loads(pin.read_bytes())["commit"]
    if not re.fullmatch("[a-f0-9]{40}", current):
        raise ValueError("invalid candidate commit")
    changes = {rev: set(git(args.kernel, "diff", "--no-renames", "--name-only", "-z", QCOM, rev)
                        .decode().rstrip("\0").split("\0")) for rev in (BEFORE, AFTER, current)}
    if changes[BEFORE] != changes[AFTER]:
        raise ValueError("the two historical revisions have different path sets")
    native = set.union(*changes.values())
    print(f"QCOM vs v7.4: {len(drift)} paths")
    for rev, paths in changes.items():
        print(f"{rev[:9]}: {len(paths)} paths, overlap: {len(paths & drift)}")

    locked = series(args.locked, LOCKED)
    full = series(args.armada, ARMADA)
    reduced = {name: data for name, data in full.items() if name.partition("-")[0] not in SKIP}
    inventory("dfed5d6", locked, native)
    targets = inventory("5fe5baf", full, native)
    inventory("5fe5baf without 0045, 1166, 1006", reduced, native)
    changed = sum(locked[name] != full[name] for name in locked.keys() & full.keys())
    print(f"series: {len(locked.keys() - full.keys())} removed, "
          f"{len(full.keys() - locked.keys())} added, {changed} changed under the same name")

    base, vanilla = work / "qcom", work / "v7.4"
    extract(args.kernel, original, native, base)
    extract(args.linux, linux, native | targets, vanilla)
    for rev, paths in changes.items():
        extract(args.kernel, tree(args.kernel, rev, *sorted(paths)), paths, work / rev[:9])
    for candidate, patches in ((vanilla, {}), (work / "full", full), (work / "reduced", reduced)):
        if patches:
            shutil.copytree(vanilla, candidate)
            replay(patches, candidate)
        for rev, paths in changes.items():
            conflicts = compare(paths, work / rev[:9], base, candidate)
            if rev == current and candidate.name == "full":
                full_conflicts = conflicts
    if args.resolve_output:
        resolve_board(work / current[:9], work / "full", full_conflicts, args.resolve_output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kernel", required=True, type=Path, help="OPD2515 kernel Git repository")
    parser.add_argument("--linux", required=True, type=Path, help="Linux Git repository containing v7.4")
    parser.add_argument("--locked", required=True, type=Path, help="dfed5d6 packages/kernel directory")
    parser.add_argument("--armada", required=True, type=Path, help="5fe5baf packages/kernel directory")
    parser.add_argument("--resolve-output", type=Path, help="new offline directory for five reviewed source files")
    with tempfile.TemporaryDirectory(prefix="opd2515-audit-") as tmp:
        audit(parser.parse_args(), Path(tmp))
