#!/usr/bin/env python3
"""Exercise offline staging with dummy data, without ARM firmware or a device."""
import hashlib
import runpy
import tempfile
from pathlib import Path

script = Path(__file__).resolve().parents[1] / "scripts/stage-armada-efi-lab.py"
lab = runpy.run_path(str(script))
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    output = root / "delta"
    inputs = {
        "EFI/Armada/ArmadaLab.efi": "manager",
        "EFI/BOOT/drivers_aa64/adtbloaderaa64.efi": "usr/lib/dtbloader/dtbloaderaa64.efi",
        "EFI/systemd/systemd-bootaa64.efi": "usr/lib/systemd/boot/efi/systemd-bootaa64.efi",
        "dtbloader/dtbs/qcom/molokai-oppo-ivy.dtb": "board",
    }
    groups = [lab["BASE"], *lab["PAIRS"].values()]
    fixtures = [(pins, {k: k for k in pins}) for pins in groups]
    for pins, paths in [*fixtures, (lab["PIN"], inputs)]:
        for name, source in paths.items():
            path = root / source
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(name.encode())
            pins[name] = hashlib.sha256(path.read_bytes()).hexdigest()

    def run(**options):
        lab["stage"](root / "manager", root, root / "board", root, root, output, **options)

    def reject(**options):
        try:
            run(**options)
        except (ValueError, FileExistsError):
            return
        raise AssertionError("invalid lab input accepted")

    assert len(lab["RADIO"]) == 5
    for name, (minimum, _) in lab["RADIO"].items():
        reject()
        (root / name).write_bytes(bytes(minimum))
    (root / "board").write_bytes(b"wrong")
    reject()
    assert not output.exists()
    (root / "board").write_bytes(lab["BOARD"].encode())
    run()
    reject()
    entry = "loader/entries/armada-opd2515-lab.conf"
    assert {p.relative_to(output).as_posix() for p in output.rglob("*") if p.is_file()} == set(inputs) | {entry}
    assert (output / entry).read_text().splitlines()[-1] == "efi /EFI/Armada/NativeTest188.efi"
    for name, source in inputs.items():
        assert (output / name).read_bytes() == (root / source).read_bytes()
    output = root / "new-menu"
    reject(candidate=192)
    (root / "NativeTest193.img").write_bytes(b"NativeTest188.img")
    reject(candidate=193)
    assert not output.exists()
    (root / "NativeTest193.img").write_bytes(b"NativeTest193.img")
    for name in lab["PAIRS"][188]:
        (root / name).unlink()
    run(candidate=193)
    assert hashlib.sha256((output / entry).read_bytes()).hexdigest() == (
        "fee9cc66adb2502c48fdc969d513522ef72b5adaa6cf1565b19dccaf479a5550")
    assert {p.relative_to(output).as_posix() for p in output.rglob("*") if p.is_file()} == set(inputs) | {entry}
    output = root / "menu194"
    (root / "NativeTest194.img").write_bytes(b"NativeTest193.img")
    reject(candidate=194)
    (root / "NativeTest194.img").write_bytes(b"NativeTest194.img")
    for name in lab["PAIRS"][193]:
        (root / name).unlink()
    run(candidate=194)
    assert (output / entry).read_text().splitlines() == [
        "title Armada OPD2515 lab 194", "efi /EFI/Armada/NativeTest194.efi"]
    output = root / "menu195"
    (root / "NativeTest195.img").write_bytes(b"NativeTest194.img")
    reject(candidate=195)
    (root / "NativeTest195.img").write_bytes(b"NativeTest195.img")
    for name in lab["PAIRS"][194]:
        (root / name).unlink()
    run(candidate=195)
    assert (output / entry).read_text().splitlines() == [
        "title Armada OPD2515 lab 195", "efi /EFI/Armada/NativeTest195.efi"]
    fixed = b"split firmware and microcode"
    lab["menu_pins"].__globals__["SPLIT_BOARD"] = hashlib.sha256(fixed).hexdigest()
    reject_board = root / "board"
    for version in sorted(v for v in lab["PAIRS"] if v > 195):
        reject_board.write_bytes(lab["BOARD"].encode())
        output = root / f"stale-menu{version}"
        reject(candidate=version)
        reject_board.write_bytes(fixed)
        output = root / f"menu{version}"
        image = root / f"NativeTest{version}.img"
        image.write_bytes(b"wrong")
        reject(candidate=version)
        image.write_bytes(image.name.encode())
        run(candidate=version)
        assert (output / lab["BOARD"]).read_bytes() == fixed
        assert (output / entry).read_text().splitlines() == [
            f"title Armada OPD2515 lab {version}", f"efi /EFI/Armada/NativeTest{version}.efi"]
print("Offline EFI lab layout and refusal checks passed")
