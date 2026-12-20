# ArmadaOS roadmap

[Hardware results](status.md) · [Deployment checklist](armada-deployment-checklist.zh-CN.md)

## Distribution and installation

- Resolve redistribution of the upstream Steam client and bundled firmware before opening rootfs downloads.
- Record a complete installation from the downloadable split image separately from the tested local build.
- Exercise filesystem expansion on a prepared tablet, including capacity reporting after reboot.
- Document creation and recovery of a stock layout after device-specific testing. A Linux-only route also needs a way to provision firmware and recover without ColorOS.

## Daily use

- Measure power and USB recovery after long battery sleep and investigate hub reconnection failures.
- Check the default Vulkan driver and Steam Game Mode independently of desktop rendering and GPU telemetry.
- Compare charging behavior with ColorOS using matching hardware and battery levels.
- Check audio capture, peripheral routing and longer gaming sessions.

Early panel bring-up has its own [historical notes](display.md).
