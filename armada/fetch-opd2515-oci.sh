#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
set -euo pipefail
umask 077

if [[ $# != 1 ]]; then
    printf 'Usage: %s NEW_OCI_CACHE\n' "$0" >&2
    exit 2
fi

here=$(cd -- "$(dirname -- "$0")" && pwd)
lock="$here/opd2515-build.lock.json"
cache=$(realpath -m -- "$1")
[[ ! -e "$cache" && ! -L "$cache" ]]
image=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["rootfs"]["image"])' "$lock")

# Rename the cache only after the original manifest and config are in place.
stage=$(mktemp -d "${cache}.download.XXXXXXXX")
printf 'Downloading the pinned Armada image to %s\n' "$stage"
skopeo copy --preserve-digests --retry-times 3 "docker://$image" "dir:$stage"

python3 - "$lock" "$stage" <<'PY'
import hashlib
import json
from pathlib import Path
import re
import sys

lock_path, cache = map(Path, sys.argv[1:])
lock = json.loads(lock_path.read_bytes())["rootfs"]
manifest = (cache / "manifest.json").read_bytes()
expected = lock["image"].split("@", 1)[1]
if "sha256:" + hashlib.sha256(manifest).hexdigest() != expected:
    sys.exit("Registry manifest does not match the pinned digest")

def blob(descriptor):
    digest = descriptor["digest"]
    if not re.fullmatch(r"sha256:[0-9a-f]{64}", digest):
        sys.exit("Unsupported OCI blob digest")
    path = cache / digest.split(":", 1)[1]
    if path.stat().st_size != descriptor["size"]:
        sys.exit(f"Wrong OCI blob size: {digest}")
    return path

document = json.loads(manifest)
layers = document["layers"]
if len(layers) != lock["layers"]:
    sys.exit("Unexpected OCI layer count")
config = blob(document["config"])
data = config.read_bytes()
if "sha256:" + hashlib.sha256(data).hexdigest() != document["config"]["digest"]:
    sys.exit("OCI config does not match its digest")
metadata = json.loads(data)
if f'{metadata["os"]}/{metadata["architecture"]}' != lock["platform"]:
    sys.exit("OCI config identifies a different platform")

paths = {blob(layer) for layer in layers}
destination = cache / "blobs" / "sha256"
destination.mkdir(parents=True)
for path in paths:
    path.rename(destination / path.name)
config.rename(cache / "config.json")
(cache / "manifest.json").rename(cache / "MANIFEST.json")
PY

mv -nT -- "$stage" "$cache"
test ! -d "$stage"
printf 'Armada OCI cache prepared at %s\n' "$cache"
