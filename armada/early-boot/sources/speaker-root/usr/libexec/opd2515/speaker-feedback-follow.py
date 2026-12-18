#!/usr/bin/env python3
"""Run the private speaker feedback PCM while applications play to the HiFi sink."""

import argparse
import os
import re
import signal
import subprocess
from threading import Event


def pulse_list(kind):
    return subprocess.check_output(
        ["pactl", "list", kind],
        encoding="utf-8",
        errors="replace",
        env={**os.environ, "LC_ALL": "C"},
        timeout=2,
    )


def firefox_player_for_stream(detail):
    process = re.search(r'(?m)^\s*application\.process\.id = "([0-9]+)"$', detail)
    if process is None:
        return None
    buses = subprocess.check_output(
        ["busctl", "--user", "--no-pager", "--no-legend", "list"],
        text=True,
        timeout=2,
    )
    players = [name for name, pid, *_ in (row.split() for row in buses.splitlines())
               if name.startswith("org.mpris.MediaPlayer2.firefox.") and pid == process[1]]
    return players[0] if len(players) == 1 else None


def mpris_is_playing(player):
    state = subprocess.check_output(
        ["busctl", "--user", "get-property", player, "/org/mpris/MediaPlayer2",
         "org.mpris.MediaPlayer2.Player", "PlaybackStatus"],
        text=True,
        timeout=2,
    )
    return state.strip() == 's "Playing"'


def output_is_playing(name):
    # pactl JSON can fail when a browser node has non-ASCII metadata.
    sinks = re.split(r"(?m)^Sink #([0-9]+)\n", pulse_list("sinks"))
    sink_id = next(
        (index for index, detail in zip(sinks[1::2], sinks[2::2])
         if re.search(rf"(?m)^\s*Name: {re.escape(name)}$", detail)
         and re.search(r"(?m)^\s*Mute: no$", detail)),
        None,
    )
    if sink_id is None:
        return False

    inputs = re.split(r"(?m)^Sink Input #[0-9]+\n", pulse_list("sink-inputs"))[1:]
    for detail in inputs:
        if not (
            re.search(rf"(?m)^\s*Sink: {sink_id}$", detail)
            and re.search(r"(?m)^\s*Corked: no$", detail)
            and re.search(r"(?m)^\s*Mute: no$", detail)
        ):
            continue
        # Speech Dispatcher's dummy backend can keep an uncorked silent
        # stream open indefinitely. Real speech backends still qualify.
        if ('application.name = "speech-dispatcher-dummy"' in detail
                and 'application.process.binary = "sd_dummy"' in detail):
            continue
        if 'application.process.binary = "firefox"' in detail:
            player = firefox_player_for_stream(detail)
            if player is not None and not mpris_is_playing(player):
                continue
        return True
    return False


def stop_feedback(process):
    if process.poll() is None:
        process.terminate()
    try:
        process.wait(timeout=2)
    except subprocess.TimeoutExpired:
        process.kill()
        process.wait()
        raise RuntimeError("Speaker feedback capture did not stop")
    print("SPEAKER_FEEDBACK_STOP", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sink", help="PipeWire PulseAudio-compatible sink name")
    parser.add_argument("--pcm", default="hw:OPD2515Speaker,1")
    args = parser.parse_args()

    shutting_down = Event()
    signal.signal(signal.SIGTERM, lambda *_: shutting_down.set())
    signal.signal(signal.SIGINT, lambda *_: shutting_down.set())
    capture = None
    try:
        while not shutting_down.is_set():
            playing = output_is_playing(args.sink)
            if capture is not None and capture.poll() is not None:
                raise RuntimeError(f"Speaker feedback capture exited with status {capture.returncode}")
            if playing and capture is None and not shutting_down.is_set():
                capture = subprocess.Popen([
                    "arecord", "-q", "-D", args.pcm, "-t", "raw", "-f", "S32_LE",
                    "-r", "48000", "-c", "2", "/dev/null",
                ])
                print("SPEAKER_FEEDBACK_START", flush=True)
            elif not playing and capture is not None:
                finished, capture = capture, None
                stop_feedback(finished)
            shutting_down.wait(0.15)
    finally:
        if capture is not None:
            stop_feedback(capture)


if __name__ == "__main__":
    main()
