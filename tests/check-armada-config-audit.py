#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Test comparison categories and make sure string values stay private."""
import contextlib
import io
from pathlib import Path
import runpy
import tempfile

audit = runpy.run_path(str(Path(__file__).resolve().parents[1] / "scripts/compare-armada-config.py"))
with tempfile.TemporaryDirectory() as temp:
    path = Path(temp) / "config"
    path.write_text('CONFIG_EXAMPLE=y # inline comment\n# CONFIG_OFF is not set\n'
                    'CONFIG_CMDLINE="hidden # example"\nCONFIG_OLD=m\n', encoding="utf-8")
    before = audit["parse"](path)
    assert before["OFF"] == "n" and before["EXAMPLE"] == "y"
    assert before["CMDLINE"] == '"hidden # example"'
    after = {"EXAMPLE": "m", "OFF": "y", "CMDLINE": '"private"', "NEW": "y"}
    output = io.StringIO()
    summary = io.StringIO()
    with contextlib.redirect_stdout(output), contextlib.redirect_stderr(summary):
        audit["compare"](before, after, [{"EXAMPLE": "y", "REQUEST": "m"}])
    report = output.getvalue()
    assert "hidden" not in report and "private" not in report
    assert "union=5 different=5" in summary.getvalue()
    for label in ("board_enabled", "request_only", "armada_only", "board_only", "value", "linkage"):
        assert f"\t{label}\t" in report
    path.write_text("CONFIG_X=y\nCONFIG_X=m\n", encoding="utf-8")
    try:
        audit["parse"](path)
    except ValueError:
        pass
    else:
        raise AssertionError("duplicate setting accepted")
print("Armada config audit checks passed")
