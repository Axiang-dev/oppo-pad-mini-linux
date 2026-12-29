# Repository guidance

This project is an unofficial OPD2515 Linux port. Read README.md,
docs/status.md, and docs/evidence.md before changing code or making a status
claim.

At the start of a session or after a context reset, read [the current test
and interruption point](docs/opd2515-active.zh-CN.md), [verified results](docs/opd2515-done.zh-CN.md)
and [open items and release checks](docs/opd2515-pending.zh-CN.md). The
[maintenance plan](docs/opd2515-upstream-plan.zh-CN.md) explains the task IDs.
Before switching tasks, record the interrupted step, temporary runtime changes,
next action and remaining checks. For each change, identify the affected
artifacts and record its verification scope before pushing.

Work on `port/opd2515-armada-alignment` in both repositories. Merge the
development branch into main when directed by the owner. Preserve the parent
test branch. Publishing images and writing devices are separate decisions.

## Technical workflow

1. Use the locked ArmadaOS inputs in armada/opd2515-build.lock.json for the desktop.
2. The diagnostic patches in kernel/patches apply only to the historical baseline in docs/sources.md.
3. Rebuild the kernel, DTB and initramfs when their inputs change.
4. Record the exact source commit, configuration hash, commands, output hashes,
   and test environment.
5. Separate direct device evidence, controlled exclusions, source analysis,
   unverified hypotheses, and superseded conclusions.
6. Change one hardware or software behavior per experiment.
7. Update docs/status.md and docs/experiments.md after a meaningful result.

## Device safety

Partition writes require explicit authorization from the device owner for each operation.
Never modify the partition table, active slot, AVB trust configuration, or boot-chain
partitions. Never change thermal, charging, or power-protection limits without
measurement and a documented rollback path.

### AI-assisted ArmadaOS installation

For an owner request to install or reinstall ArmadaOS, follow
[the first-install checks](docs/first-install.zh-CN.md) and
[the Agent guide](docs/agent-install.zh-CN.md). Ask the owner to verify bootloader
unlock and the existing GBL/BDS menu. In ColorOS, run `scripts/armada-agent.ps1 -Action Inspect`.
The supported dual-boot layout has `armada-esp` on sda16 and `armada-root` on sda17.
Stop at the prerequisite report if a different layout is present.

- Use `Prepare -RootfsDirectory` for matching prebuilt rootfs parts. It joins
  and verifies the root image on Windows and collects local firmware over ADB.
  Reuse an existing verified installation package when available. Maintainers
  can explicitly use `-BuildFromSource`. Keep device inputs and logs private.
- Run `Plan` for the selected device and package. Show the owner the model,
  partition paths, image SHA-256, what will be overwritten and the ColorOS
  recovery route. Establish the owner's backup or explicit decision to
  discard the existing Armada data. Obtain confirmation for this plan before
  calling `Install` with its `PlanId`.
- Preserve other partitions and EFI entries. A partition layout mismatch or
  conflicting EFI content requires a supported recovery or migration plan.
  A reported transfer failure does not authorize different write commands.
- Record installation, filesystem readback and boot evidence separately.
  Ask the owner to select the new EFI entry in BDS and confirm the desktop
  when physical interaction is required.

### Optional storage growth

After booting ArmadaOS, follow [the storage guide](docs/storage.zh-CN.md).
Report the current filesystem size and existing partition limit before asking for
a target. Require separate owner approval before growth. Never repartition.

### Development experiments

Early RAM-only tests used boot_b on one unit. Never use that historical path for ArmadaOS installation or recovery.

A visible image, repeated cold boot, and recovery return are separate acceptance
criteria. A DRM card, a framebuffer node, a module load, or an increasing frame
counter does not demonstrate visible display output.

## Public repository rules

Do not commit device serial numbers, USB identifiers, MAC addresses, user data,
account credentials, private keys, vendor firmware, complete partition images,
private logs, or build caches. Run tests/check-repository.py before every push.

Do not describe diagnostic patches as upstream-ready. Do not add a working
status without a traceable device result.
