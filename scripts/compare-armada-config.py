#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Compare resolved Armada and OPD2515 configs, optionally with upstream requests."""
import argparse
from collections import Counter
from pathlib import Path
import re
import sys


def parse(path):
    options = {}
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        line = line.strip()
        disabled = re.fullmatch(r"# CONFIG_(\w+) is not set", line)
        if disabled:
            key, value = disabled[1], "n"
        elif line.startswith("CONFIG_"):
            setting = re.fullmatch(r'CONFIG_(\w+)=("(?:[^"\\]|\\.)*"|[^\s#"]+)\s*(?:#.*)?', line)
            if not setting:
                raise ValueError(f"Invalid assignment at {path.name}:{number}")
            key, value = setting.groups()
        else:
            continue
        if key in options:
            raise ValueError(f"Duplicate CONFIG_{key} at {path.name}:{number}")
        options[key] = value
    if not options:
        raise ValueError(f"No kernel options in {path.name}")
    return options


def compare(upstream, board, requests):
    keys = upstream.keys() | board.keys()
    counts = Counter()
    print("option\tdifference\tarmada\topd2515" + "".join(f"\trequest_{i+1}" for i in range(len(requests))))
    for key in sorted(keys.union(*requests)):
        a, b = upstream.get(key), board.get(key)
        want = [r.get(key) for r in requests]
        kind = "request_only"
        if a != b:
            if a is None:
                kind = "board_only"
            elif b is None:
                kind = "armada_only"
            elif {a, b} == {"m", "y"}:
                kind = "linkage"
            elif a in ("m", "y") and b == "n":
                kind = "board_disabled"
            elif b in ("m", "y") and a == "n":
                kind = "board_enabled"
            else:
                kind = "value"
            counts[kind] += 1
        elif not any(v is not None and v != b for v in want):
            continue
        # Do not expose local paths, boot arguments, hostnames or key names.
        def display(value):
            if value is None:
                return "-"
            return "string" if value.startswith('"') else value
        print("CONFIG_" + key, kind, *map(display, [a, b, *want]), sep="\t")
    print(f"armada={len(upstream)} board={len(board)} union={len(keys)} "
          f"different={sum(counts.values())} {dict(counts)}", file=sys.stderr)
    for i, options in enumerate(requests, 1):
        mismatches = sum(board.get(k) != v for k, v in options.items())
        print(f"request_{i}={len(options)} non_exact={mismatches}", file=sys.stderr)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("armada", type=Path)
    parser.add_argument("board", type=Path)
    parser.add_argument("requests", nargs="*", type=Path)
    args = parser.parse_args()
    try:
        compare(parse(args.armada), parse(args.board), [parse(p) for p in args.requests])
    except (ValueError, OSError) as err:
        parser.error(str(err))
