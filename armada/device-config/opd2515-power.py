#!/usr/bin/python3
# SPDX-License-Identifier: GPL-2.0-only
"""Desktop front end to the same power daemon used by SteamOS Manager."""
import ast
import locale
from pathlib import Path
import subprocess

POWER = "/usr/bin/armada-power"
CPU = Path("/sys/devices/system/cpu/cpufreq")
GPU = Path("/sys/class/devfreq/3d00000.gpu")
ZH = (locale.getlocale()[0] or "").startswith("zh")
PROFILES = ("Eco", "Balanced", "Performance")


def tr(en, zh):
    return zh if ZH else en


def dialog(*args):
    return subprocess.run(["/usr/bin/kdialog", "--title", tr("Armada Performance", "Armada 性能管理"),
                           *args], text=True, stdout=subprocess.PIPE, check=False)


def power(*args):
    return subprocess.check_output([POWER, *args], text=True, timeout=10).strip()


def number(path):
    return int(path.read_text().strip())


def profile_labels():
    # armada-power status omits AvailableProfiles. The daemon resolves labels
    # before IDs, so even stock-looking names could be assigned to other modes.
    from gi.repository import Gio, GLib
    try:
        bus = Gio.bus_get_sync(Gio.BusType.SYSTEM, None)
        reply = bus.call_sync(
            "org.armada.Power", "/org/armada/Power", "org.freedesktop.DBus.Properties", "Get",
            GLib.Variant("(ss)", ("org.armada.Power1", "AvailableProfiles")),
            GLib.VariantType.new("(v)"), Gio.DBusCallFlags.NONE, 2000, None)
    except GLib.Error as error:
        raise OSError(str(error)) from error
    return tuple(reply.unpack()[0])


def read_status():
    data = dict(line.split("=", 1) for line in power("status").splitlines() if "=" in line)
    if data["suspended"] != "False" or data["gpu_level"] not in ("auto", "manual"):
        raise ValueError("Power management unavailable")
    if data["profile"] not in PROFILES or profile_labels() != PROFILES:
        raise ValueError(tr("This menu requires the standard Armada profile names and order.",
                            "此菜单需要 Armada 原有的档位名称和顺序。"))
    return data


def limits(status):
    """Compare the daemon's requested limits to the current kernel limits."""
    caps = ast.literal_eval(status["cpu_caps"])
    if not isinstance(caps, dict) or set(caps) != {"policy0", "policy6"}:
        raise ValueError("Unexpected CPU topology")
    policies = ("policy0", "policy6")
    cpu = [number(CPU / key / "scaling_max_freq") for key in policies]
    # GetStatus reports CPU caps only. Steam may override a governor at runtime.
    governors = [(CPU / key / "scaling_governor").read_text().strip() for key in policies]
    low, high = [number(GPU / k) // 1000000 for k in ("min_freq", "max_freq")]
    gpu_governor = (GPU / "governor").read_text().strip()
    manual = status["gpu_level"] == "manual"
    if manual:
        target = int(status["manual_gpu_clock"])
        expected = (target, target, "userspace")
        mode = tr("Manual", "手动")
    else:
        expected = (int(status["gpu_auto_min"]), int(status["gpu_auto_max"]), "simple_ondemand")
        mode = tr("Auto", "自动")
    span = str(low) if low == high else f"{low}–{high}"
    text = (tr("CPU limits", "CPU 上限") + f"   {cpu[0]/1000:g} / {cpu[1]/1000:g} MHz\n"
            + tr("CPU governors", "CPU 调频策略") + "   " + " / ".join(governors)
            + f"\nGPU   {mode} · {span} MHz · {gpu_governor}")
    if governors[0] != governors[1]:
        text += tr("\nCPU groups use different governors.", "\n两组 CPU 的调频策略不同。")
    if cpu != [caps[key] for key in policies]:
        text += tr("\nCPU limits differ from the profile.", "\nCPU 上限与当前档位不一致。")
    if (low, high, gpu_governor) != expected:
        text += tr("\nGPU settings differ from the request.", "\nGPU 实际设置与请求不一致。")
        if manual:
            text += tr(" Requested", " 目标") + f" {target} MHz"
    return text


def selection_state(status):
    # Ignore changing fan/temperature samples. Check the displayed kernel
    # policy as well as the daemon targets, which Steam can change separately.
    return tuple(status.get(k) for k in ("profile", "gpu_level", "manual_gpu_clock",
                                         "gpu_auto_min", "gpu_auto_max", "cpu_caps"))


def main():
    profiles = {name: tr(name, zh) for name, zh in zip(PROFILES, ("省电", "均衡", "性能"))}
    state = read_status()
    label = profiles[state["profile"]]
    before = selection_state(state)
    displayed = limits(state)
    text = tr("Current profile", "当前模式") + " · " + label + "\n" + displayed
    options = list(profiles.items())
    if state["gpu_level"] == "manual":
        text += tr("\nProfile changes keep your manual GPU clock.", "\n切换模式会保留手动 GPU 频率。")
        options.append(("gpu-auto", tr("Restore automatic GPU control", "恢复 GPU 自动调频")))
    result = dialog("--default", state["profile"], "--menu", text,
                    *(field for pair in options for field in pair))
    if result.returncode:
        return
    choice = result.stdout.strip()
    if choice not in dict(options):
        raise ValueError("Invalid selection")
    requested = state["profile"] if choice == "gpu-auto" else choice
    if requested == "Performance" and dialog("--warningyesno", tr(
            "Performance can hold the GPU at its maximum clock and increase heat and power use. Continue?",
            "性能模式可能让 GPU 持续使用最高频率，增加发热和耗电。继续吗？")).returncode:
        return
    current = read_status()
    if selection_state(current) != before or limits(current) != displayed:
        dialog("--msgbox", tr("Power settings changed. Reopen the menu to review them.",
                              "性能设置已变化，请重新打开菜单确认。"))
        return
    if choice == "gpu-auto":
        power("gpu-auto")
    else:
        power("profile", choice)
    after = read_status()
    if after["profile"] != requested:
        raise ValueError("Profile mismatch")
    expected_gpu = "auto" if choice == "gpu-auto" else current["gpu_level"]
    if after["gpu_level"] != expected_gpu:
        raise ValueError("GPU mode mismatch")
    if expected_gpu == "manual" and after["manual_gpu_clock"] != current["manual_gpu_clock"]:
        raise ValueError("Manual GPU clock mismatch")
    dialog("--msgbox", profiles[after["profile"]] + "\n" + limits(after))


if __name__ == "__main__":
    try:
        main()
    except (OSError, KeyError, ValueError, SyntaxError, subprocess.SubprocessError) as error:
        dialog("--error", tr("Could not verify the Armada power settings.",
                              "无法确认 Armada 性能设置，请检查电源服务。") + "\n" + str(error))
        raise SystemExit(1)
