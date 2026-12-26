# SPDX-License-Identifier: GPL-2.0-only
"""Exercise the Steam setup check against mock client state."""
from pathlib import Path
import runpy
import subprocess

helper = Path(__file__).resolve().parents[1] / "armada/device-config/steam-setup.py"
expr = runpy.run_path(str(helper))["EXPR"]
test = """
const assert = require("node:assert/strict");
async function check(opts, expected) {
    let calls = 0;
    const setup = {
        GetOOBEStage1Complete: () => !opts.fresh,
        GetOOBEStage2Complete: () => opts.done || calls > 0,
        SetOOBEStage2Complete: async () => { calls++; }
    };
    const lock = {
        isParentalLocked:false, isKioskModeLocked:false, isRemotePlayLocked:false,
        get isOOBEModeLocked() { return !calls && !opts.unlocked; },
        GetURLBlockedReason: url => calls ? 0 : url.includes("community") ? opts.reason ?? 5 : 5,
        ...opts
    };
    const modules = opts.unknown ? {} : {54587:{op:setup},54069:{jR:lock}};
    const load = id => modules[id];
    load.m = modules;
    const window = {webpackChunksteamui:{push: ([,,cb]) => cb(load)}};
    const state = await EXPRESSION;
    assert.equal(state, expected);
    assert.equal(calls, expected === "recovered" ? 1 : 0);
}
(async () => {
    await check({}, "recovered");
    await check({done:true}, "complete");
    await check({unknown:true}, "unsupported");
    await check({fresh:true}, "waiting");
    await check({unlocked:true}, "waiting");
    for (const field of ["isParentalLocked", "isKioskModeLocked", "isRemotePlayLocked"])
        await check({[field]:true}, "other restriction");
    await check({reason:3}, "other restriction");
    await check({isParentalLocked:undefined}, "other restriction");
})().catch(error => {console.error(error);process.exitCode=1;});
"""
subprocess.run(["node", "-"], input=test.replace("EXPRESSION", expr), text=True, check=True)
