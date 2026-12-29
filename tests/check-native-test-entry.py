#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Exercise EFI name and firmware checks before any compiler is invoked."""
import runpy
import tempfile
from pathlib import Path

package = runpy.run_path(str(Path(__file__).resolve().parents[1] /
                             "armada/early-boot/efi/build-boot-pair.py"))["package"]
with tempfile.TemporaryDirectory() as temp:
    base = Path(temp)
    image = base / "empty"
    image.touch()
    out = base / "result"

    def check(entry, radio, expected):
        try:
            package(image, base, out, entry, image if radio else None)
        except ValueError as error:
            assert expected in str(error), (entry, error)
        else:
            raise AssertionError(entry)
        assert not out.exists()

    for name in ("NativeTest188", "NativeTest191", "NativeArmadaLocal",
                 "NativeArmadaMaint", "NativeArmadaRadio", "NativeDesk198",
                 "NativeMesa198", "NativeMesa199"):
        check(name, False, "radio firmware variant")
        check(name, True, "ARM64 Linux Image")
    for name in ("NativeTest", "NativeTest0", "NativeTest0191", "NativeTest191x"):
        check(name, False, "positive build number")
        check(name, True, "positive build number")
    check("NativeGh184Runtime", True, "radio firmware variant")
    check("NativeGh184Runtime", False, "ARM64 Linux Image")
    check("NativeTest191/other", True, "EFI entry name")
print("Native EFI entry checks passed")
