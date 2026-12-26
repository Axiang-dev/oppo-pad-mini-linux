# SPDX-License-Identifier: GPL-2.0-only
"""Recover the two-stage Steam Deck desktop setup regression (Valve #13910)."""
import http.client
import json
import os
from pathlib import Path
import time
from urllib.parse import urlsplit

HOME = Path("/var/home/armada")
STEAM = HOME / ".local/share/Steam/steamrtarm64"
# The module IDs and reason code belong to the tested Steam build.
# Unknown clients must leave the setup state unchanged.
EXPR = """(async () => {
    let require;
    window.webpackChunksteamui.push([[Math.floor(Math.random()*1e9)+1e9], {}, r => {require=r}]);
    if (!require.m[54587] || !require.m[54069]) return "unsupported";
    const setup = require(54587).op, lock = require(54069).jR;
    const reason = url => lock.GetURLBlockedReason(url);
    const store = "https://store.steampowered.com/", community = "https://steamcommunity.com/";
    if (setup.GetOOBEStage2Complete() !== false) return setup.GetOOBEStage2Complete() === true ? "complete" : "unsupported";
    if (!setup.GetOOBEStage1Complete() || !lock.isOOBEModeLocked) return "waiting";
    if (lock.isParentalLocked !== false || lock.isKioskModeLocked !== false || lock.isRemotePlayLocked !== false ||
        reason(store) !== 5 || reason(community) !== 5) return "other restriction";
    await setup.SetOOBEStage2Complete();
    return setup.GetOOBEStage2Complete() && !lock.isOOBEModeLocked &&
        reason(store) === 0 && reason(community) === 0 ? "recovered" : "unconfirmed";
})()"""


def client():
    pid = int((HOME / ".steam/steam.pid").read_text())
    proc = Path("/proc") / str(pid)
    if proc.stat().st_uid != os.getuid() or not (proc / "exe").samefile(STEAM / "steam"):
        return None
    args = (proc / "cmdline").read_bytes().split(b"\0")
    if b"-steamdeck" in args and not {b"-gamepadui", b"-bigpicture"}.intersection(args):
        return pid
    return None


def check():
    import websocket
    conn = http.client.HTTPConnection("127.0.0.1", 8080, timeout=2)
    try:
        conn.request("GET", "/json/list")
        pages = json.loads(conn.getresponse().read(1024 * 1024))
    finally:
        conn.close()
    shared = [p for p in pages if p.get("title", "").lower() == "sharedjscontext"]
    if len(shared) != 1:
        return "waiting"
    url = shared[0]["webSocketDebuggerUrl"]
    target = urlsplit(url)
    if target.scheme != "ws" or target.netloc != "127.0.0.1:8080" or not target.path.startswith("/devtools/page/"):
        return "unsupported"
    ws = websocket.create_connection(url, timeout=3, suppress_origin=True, redirect_limit=0,
                                     http_no_proxy=["127.0.0.1"])
    try:
        ws.send(json.dumps({"id": 1, "method": "Runtime.evaluate", "params": {
            "expression": EXPR, "awaitPromise": True, "returnByValue": True}}))
        reply = json.loads(ws.recv())
        if reply.get("id") == 1:
            return reply["result"]["result"].get("value", "unsupported")
        return "waiting"
    finally:
        ws.close()


def main():
    import websocket
    try:
        pid = client()
    except (OSError, ValueError):
        return
    if not pid:
        return
    for _ in range(24):
        time.sleep(3)
        try:
            if client() != pid:
                return
            state = check()
        except (OSError, http.client.HTTPException, websocket.WebSocketException):
            continue
        if state != "waiting":
            print("Steam setup:", state)
            return


if __name__ == "__main__":
    main()
