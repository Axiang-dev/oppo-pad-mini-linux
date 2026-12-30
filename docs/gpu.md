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

On this branch the host service uses Armada's `armada_game_tweaks` to
merge global and per-game settings for Proton 11.0 (ARM64). The service
watches both upstream settings files, Proton and the three drivers' libraries
and manifests. As in Armada's `armada-game-launch`, the first nonzero numeric
ID in `STEAM_COMPAT_APP_ID`, `SteamAppId`, `SteamGameId` selects the game.
An explicit Vulkan manifest takes priority over Steam's multi-driver
discovery list. For a custom driver, use Armada's launcher.

An available per-game or global selection wins. The system Stable library
in the tested 26.2.6 image rejected Adreno 829. The helper excludes that
exact digest and rechecks the library on package changes. If a built-in
selection is absent, unreadable or incompatible, the helper prefers
Devel, then WinNative. Both enumerated the GPU on #194. An unspecified
selection follows the same order. Unknown selections and systems with no
eligible driver retain loader discovery, which can expose software rendering.
An explicit manifest bypasses these checks.

When the helper selects a driver, it uses Armada's per-driver vkd3d-proton
cache layout under `STEAM_COMPAT_SHADER_PATH`. It respects a custom cache
path. A broken manifest skips only that driver. The service records the
digests of its generated manifests in `opd2515-turnip.json` so a package
upgrade can refresh unchanged files while leaving local edits alone.

Set Steam launch options to `OPD2515_TURNIP=0 %command%` to bypass the
tablet helper. Only Alien Swarm (630) receives the sysmem and 720p workarounds.
[Two games on #200](experiments.md#turnip-on-200-and-linux-74-conflict-rehearsal) exercised different drivers. The helper accepts the original four-space manifest and checks the library digest at launch. Native Linux games and other Proton versions keep their settings.
The installer migrates known unchanged helpers and preserves custom scripts.
