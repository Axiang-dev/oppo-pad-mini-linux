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


def tr(en, zh):
    return zh if ZH else en


def dialog(*args):
    return subprocess.run(["/usr/bin/kdialog", "--title", tr("Armada Performance", "Armada 性能管理"),
                           *args], text=True, stdout=subprocess.PIPE, check=False)


def power(*args):
    return subprocess.check_output([POWER, *args], text=True, timeout=10).strip()


def number(path):
    return int(path.read_text().strip())


def read_status():
    data = dict(line.split("=", 1) for line in power("status").splitlines() if "=" in line)
    if data["suspended"] != "False" or data["gpu_level"] not in ("auto", "manual"):
        raise ValueError("Power management unavailable")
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


def main():
    profiles = {"Eco": tr("Eco", "省电"), "Balanced": tr("Balanced", "均衡"),
                "Performance": tr("Performance", "性能")}
    state = read_status()
    label = profiles[state["profile"]]
    text = tr("Current profile", "当前模式") + " · " + label + "\n" + limits(state)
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
    if choice == "Performance" and dialog("--warningyesno", tr(
            "Performance can hold the GPU at its maximum clock and increase heat and power use. Continue?",
            "性能模式可能让 GPU 持续使用最高频率，增加发热和耗电。继续吗？")).returncode:
        return
    if choice == "gpu-auto":
        power("gpu-auto")
    else:
        power("profile", choice)
    after = read_status()
    if choice == "gpu-auto":
        if after["gpu_level"] != "auto":
            raise ValueError("GPU mode mismatch")
    elif after["profile"] != choice:
        raise ValueError("Profile mismatch")
    dialog("--msgbox", profiles[after["profile"]] + "\n" + limits(after))


if __name__ == "__main__":
    try:
        main()
    except (OSError, KeyError, ValueError, SyntaxError, subprocess.SubprocessError) as error:
        dialog("--error", tr("Could not verify the Armada power settings.",
                              "无法确认 Armada 性能设置，请检查电源服务。") + "\n" + str(error))
        raise SystemExit(1)
