#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Compare DPU writes from trusted local OPD2515 kernel revisions on the host."""
from pathlib import Path
import re
import subprocess
import sys
import tempfile

DPU = "drivers/gpu/drm/msm/disp/dpu1/"
BASE = "6a876df4686788cd39128b62d7fcbff62f39278f"
PREVIOUS = "c18a974843710d76f3065cb030ae0ce8fd62eb9d"
STUBS = r"""
#include <errno.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdint.h>
typedef uint32_t u32;
#define BIT(x) (1u << (x))
#define DPU_REG_WRITE(c, offset, value) printf("%x %x\n", (unsigned)(offset), (unsigned)(value))
#define drm_mode_vrefresh(m) ((m)->hz)
static bool opd;
#define of_machine_is_compatible(name) opd
#define dpu_hw_intf_use_opd2515_panel_te() opd
struct dpu_hw_blk_reg_map { int unused; };
struct dpu_hw_intf { struct dpu_hw_blk_reg_map hw; };
struct dpu_hw_tear_check {
    int hw_vsync_mode, vsync_count, sync_cfg_height, vsync_init_val;
    int sync_threshold_start, sync_threshold_continue, start_pos, rd_ptr_irq;
    int wr_ptr_irq, detect_ctrl;
};
"""
START = """
int main(int argc, char **argv) {
    opd = argc > 1;
    struct dpu_hw_intf intf = {0};
    const unsigned vsync_hz = 19200000;
    for (int hz = 60; hz <= 144; hz += 12) {
        struct { int vtotal, vdisplay, hz; } screen = {2560, 2520, hz}, *mode = &screen;
        struct dpu_hw_tear_check tc_cfg = {0};
"""
END = """
        if (dpu_hw_intf_enable_te(&intf, &tc_cfg)) return 1;
    }
    return 0;
}
"""


def collect(tree, rev, opd, dest):
    def source(filename):
        return subprocess.check_output(["git", "-C", tree, "show", rev + ":" + DPU + filename], text=True)

    encoder = source("dpu_encoder_phys_cmd.c")
    intf = source("dpu_hw_intf.c")
    constants = re.findall(r"^#define (?:INTF_TEAR_|DEFAULT_TEARCHECK_).*", intf + "\n" + encoder, re.M)
    start = encoder.index("tc_cfg.vsync_count =")
    assignments = encoder[start:encoder.index("DPU_DEBUG_CMDENC(", start)]
    start = intf.index("static int dpu_hw_intf_enable_te(")
    enable = intf[start:intf.index("\n}", start) + 2]
    program = "\n".join([STUBS, *constants, enable, START, assignments, END])
    subprocess.run(["cc", "-std=c11", "-x", "c", "-", "-o", dest], input=program, text=True, check=True)
    return subprocess.check_output([dest] + (["tablet"] if opd else [])).splitlines()


if __name__ == "__main__":
    if len(sys.argv) != 2 or not __debug__:
        sys.exit("Usage: python3 tests/check-dpu-te.py TRUSTED_KERNEL_GIT_DIR")
    tree = Path(sys.argv[1])
    with tempfile.TemporaryDirectory() as tmp:
        for ref, tablet, count in ((PREVIOUS, True, 10), (BASE, False, 8)):
            old = collect(tree, ref, tablet, Path(tmp) / "ref")
            new = collect(tree, "HEAD", tablet, Path(tmp) / "new")
            assert len(old) == 8 * count and old == new, (ref, old[:count], new[:count])
    print("Matched the #195 panel and Qualcomm generic TE register writes in eight synthetic modes")
