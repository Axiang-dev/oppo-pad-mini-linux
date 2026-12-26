# ArmadaOS roadmap

[Current hardware results](status.md) · [Deployment checklist](armada-deployment-checklist.zh-CN.md) · [OPD2515 upstream alignment plan and progress (Chinese)](opd2515-upstream-plan.zh-CN.md)

## Installation and maintenance

- Document first-time partition preparation and recovery on a stock layout after device-specific testing.
- Exercise filesystem expansion on a prepared tablet, including capacity reporting after reboot.
- Establish an upgrade path that keeps ArmadaOS data. Preview 2 uses the reinstall path.
- A ColorOS-free installation needs a way to provision per-device firmware and recover the tablet.
- Review distribution permissions when changing the base image or bundled software.

## Daily use

- Check default Vulkan and Steam Game Mode independently of desktop rendering and GPU telemetry.
- Assess extended battery sleep, USB recovery and intermittent display corruption after wake.
- Compare charging behavior with ColorOS using matching hardware and battery levels.
- Check audio capture, peripheral routing and longer gaming sessions.

Early panel bring-up has its own [historical notes](display.md).
