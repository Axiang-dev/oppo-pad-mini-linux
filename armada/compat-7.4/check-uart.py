#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Compile the reviewed GENI callbacks with synthetic UART/PM and IRQ accounting."""
from pathlib import Path
import subprocess
import sys
import tempfile

STUBS = r"""
#include <assert.h>
#include <stdbool.h>
#include <stdio.h>
#include <string.h>
struct device_node { int unused; };
struct device { struct device_node *of_node; };
struct uart_port { void *private_data; int irq; };
struct qcom_geni_serial_port { struct uart_port uport; bool suspend_irq_masked; int se; };
struct qcom_geni_private_data { int drv; };
static struct qcom_geni_serial_port port0;
static struct device_node bt;
static bool console, console_suspend_enabled, board, radio, wake;
static int irq, depth, held, fail, refs, initial;
#define dev_get_drvdata(dev) (&port0)
#define uart_console(p) console
#define geni_icc_set_tag(...) ((void)0)
#define geni_icc_set_bw(...) ((void)0)
static void disable_irq(int n) { assert(n == irq); depth++; }
static void enable_irq(int n) { assert(n == irq && depth > initial); depth--; }
static bool of_machine_is_compatible(const char *s) { return board && !strcmp(s,"oppo,opd2515"); }
static struct device_node *of_get_compatible_child(struct device_node *n, const char *s) {
    if (!radio || strcmp(s, "qcom,wcn7750-bt")) return NULL;
    refs++;
    return &bt;
}
static void of_node_put(struct device_node *n) { if (n) refs--; }
static int uart_suspend_port(int drv, struct uart_port *u) {
    assert(depth == initial + !console);
    if (fail == 1) return -1;
    if (!console && !wake && !initial) { disable_irq(u->irq); held=1; }
    return 0;
}
static int uart_resume_port(int drv, struct uart_port *u) {
    if (held) { enable_irq(u->irq); held=0; }
    return fail == 4 ? -4 : 0;
}
static int pm_runtime_force_suspend(struct device *d) {
    assert(depth == initial + held + (!console && !(board && radio)));
    return fail == 2 ? -2 : 0;
}
static int pm_runtime_force_resume(struct device *d) { return fail == 3 ? -3 : 0; }
static int pm_runtime_resume(struct device *d) { return 0; }
"""

MAIN = r"""
int main(void) {
    struct qcom_geni_private_data pd = {0};
    struct device dev = {0};
    port0.uport.private_data = &pd;
    port0.uport.irq = irq = 17;
    int count=0;
    for (int mask=0; mask<64; mask++) {
        board=mask&1; radio=mask&2; wake=mask&4; console=mask&8;
        console_suspend_enabled=mask&16; initial=!!(mask&32);
        for (fail=0; fail<=4; fail++) {
            refs=held=0; depth=initial;
            int rc=qcom_geni_serial_suspend(&dev);
            bool skip = console && !console_suspend_enabled;
            if (fail==1 || (fail==2 && !skip)) {
                assert(rc == -fail);
            } else {
                assert(!rc && refs == 0);
                assert(depth == initial + held + (!console && !(board && radio)));
                rc=qcom_geni_serial_resume(&dev);
                assert(rc == ((fail==4 || (fail==3 && !skip)) ? -fail : 0));
            }
            /* Failure to power the UART leaves serial core's mask alone. */
            assert(depth == initial + held && refs == 0 && !port0.suspend_irq_masked);
            assert(!held || fail == 3);
            count++;
        }
    }
    printf("%d UART suspend/resume cases passed\n", count);
}
"""


def check(path):
    text = path.read_text()
    start = text.index("static void qcom_geni_serial_unmask_irq(")
    end = text.index("\n}", text.index("static int qcom_geni_serial_resume(", start)) + 2
    with tempfile.TemporaryDirectory() as directory:
        binary = Path(directory) / "uart"
        subprocess.run(["cc", "-std=c11", "-Wall", "-Werror", "-x", "c", "-", "-o", binary],
                       input=STUBS + text[start:end] + MAIN, text=True, check=True)
        subprocess.run([binary], check=True)


if __name__ == "__main__":
    check(Path(sys.argv[1]))
