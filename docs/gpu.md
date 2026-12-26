# Adreno GPU bring-up

The target GPU is Adreno 829 with vendor generation 8.9.0 and GPU identifier
`0x44030a00`. The vendor tree also identifies GMU generation 8 and chip identifier
`0x8090000`.

## ArmadaOS results

Kernel #184 detected Adreno 829. Dragging a window increased reported GPU
load. Earlier installations ran WRC 9 and Euro Truck Simulator 2. On a clean
build the default Vulkan stack failed to identify the GPU in one test.
Monitor readings alone cannot confirm Vulkan acceleration or game compatibility.

See [device results](armada-deployment-checklist.zh-CN.md) and the
[monitor build](../armada/OPD2515-BASELINE.md) for the tested scope.
OpenGL, Vulkan, sustained performance and fault recovery need separate measurements.
The earlier RAM-only display experiments used a different kernel path.

## Research entry points

Search source and mail archives by exact identifiers rather than copying another
Adreno generation:

- `0x44030a00`
- Adreno 829 or compatible vendor strings
- `gen8-gmu`
- `0x8090000`
- Molokai, Kaanapali, and adjacent sm8850-family device trees
- `a8xx_catalog`, GMU firmware naming, and power-domain tables
- Linux DRM/MSM and MSM DRM mailing-list patch series

Upstream code and matching hardware evidence must agree before this repository
claims GPU support.

## Acceptance

GPU support is accepted only when the renderer identifies the hardware device,
golden rendered output is pixel-correct, GPU hang and recovery paths pass, and an
application reaches the device through the normal Linux graphics stack. OpenGL and
Vulkan require separate functional tests.

## Maintenance branch ARM Proton defaults

The default library's Proton 11.0 (ARM64) uses the host devel Turnip driver
when the container can see both the ICD and the driver. Set Steam launch
options to `OPD2515_TURNIP=0 %command%` to skip the override for one game.
Only Alien Swarm (630) has device gameplay evidence and receives the sysmem
and 720p workarounds. Other titles still need gameplay testing. Native Linux
games, OpenGL and other Proton versions retain their existing settings.
The installer migrates the two known unmodified Alien Swarm configurations
and leaves custom settings alone.
