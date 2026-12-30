# 在电脑上演练 ArmadaOS 增量更新和回退

只对 **#195、#197 或 #198 的私有目录副本** 操作。先检查升级包和旧版文件，再暂存新版、备份要替换的旧文件，最后切换 ArmadaLab 菜单。回退只需要副本、备份和同一版仓库脚本。脚本不连接平板，不挂载或写入分区。Preview 2 的安装器仍会覆盖根分区，不能用它做保留数据更新。

## [2026-12-30 · Linux 7.4 本地候选 #201](experiments.md#native-test-201)

本文数字版更新清单截至 #200。#201 使用独立 7.4 内核后缀，尚未接入增量工具，不可用旧清单代替。

## 准备

使用 Linux 或 WSL 的 Linux 文件系统，Python 3.11 或更新版本。在仓库外准备两个互不包含的目录，归当前用户所有，权限均为 `0700`。保持副本静止，运行期间不要让别的程序写入。示例使用以下目录名。

- `$HOME/opd2515-lab/copy/esp/` 和 `$HOME/opd2515-lab/copy/root/` 是同一套起始系统的普通文件副本。保留原来的相对路径、权限和所有者。不要传入正在使用的系统、挂载点、绑定挂载或符号链接。另留一份未改动的原始副本。
- `$HOME/opd2515-lab/delta/` 是[增量组装工具](../scripts/stage-armada-update.py)生成的完整目录，含 `plan.json`、`esp/` 和 `root/`。候选编号必须与[检查工具](../scripts/inspect-armada-update.py)锁定的清单摘要一致。不要手改清单或用另一版脚本重算摘要来绕过检查。

完整副本、升级包和回退目录都留在本机。调试镜像可能包含管理员串口，不能用作公开安装包。

## #198 直接升级到 #200

无需先装 #199。把下文组装命令中的输入换成已校验的 `NativeTest200` 两个文件、对应的模块包和 #200 菜单目录，使用 `--candidate 200`。检查与回退均使用 `candidate=200`。请保留 #198 的原始副本。

这条路径加入 maint16 模块、新启动文件和 `/etc/ld.so.conf.d/00-opd2515-mesa.conf`，替换原来的 Gamescope 会话，最后切换菜单。配置目录必须存在，Mesa 配置文件必须不存在，原有会话及系统库必须匹配记录。旧版清单使用[存档会话](../armada/archive/197/opd2515-gamescope-session)，不会跟随当前默认值变化。遇到自定义内容先保留，不要手动改摘要。

[本次目录演练](experiments.md#install-and-rollback-boundaries)校验 1,790 项，回退后原有 69 个路径与元数据一致。真机经机主单独授权，在重挂校验后删除了 #198 两个启动文件。目录演练的回退命令仅用于电脑副本，平板现在要回旧版需要重装对应的旧启动文件。

## #195 直接升级到 #197

#197 的内核模块目录是 `7.4.0-rc1-opd2515-maint13`。直接从 #195 演练，无需先装 #196。旧版 #196 只用作对照，仍可检查已经保存的原包。如果当前源码生成的 #196 清单与历史摘要不一致，组装工具会在生成输出目录前停止。

如果还没有增量包，在仓库根目录用同一候选的两份输入生成。`$native` 指向含 `NativeTest197.efi`、`NativeTest197.img` 和 `kernel-modules.tar.xz` 的目录。`$menu` 指向[菜单组装工具](../scripts/stage-armada-efi-lab.py)用 `--candidate 197` 生成的目录。输出目录应当尚不存在。

```sh
python3 -B scripts/stage-armada-update.py --candidate 197 \
    --native "$native" --prepared "$menu" --output "$HOME/opd2515-lab/delta"
```

#197 额外加入 `/usr/libexec/armada/opd2515-gamescope`（0755）和 `/etc/gamescope-session-plus/sessions.d/steam`（0644）。原系统已存在任一同名文件时，工具会停止并保留原设置。只有会话配置的两级父目录允许按需新建。

## #197 到 #198 的显示对照

只对已经装好 #197 的副本使用。把上面的两个输入目录换成 #198 原生版和对应菜单，在组装命令中使用 `--candidate 198`，并在后续命令中设置 `candidate=198`。这份增量只包含启动文件、菜单条目和 maint14 模块。检查时需要原来的 maint13 模块索引、#197 的启动文件以及六个未改动的桌面文件。板级设备树沿用 #197。对照镜像本身仍有 [KWin 软件渲染问题](experiments.md#native-test-198)，请勿用作日常安装镜像。

## #198 到 #199 的面板时序对照

从 #198 副本开始，使用 #199 原生启动文件、模块包和对应菜单。组装时指定 `--candidate 199`，后续命令设置 `candidate=199`。检查原有 maint14 模块索引，新增 maint15，沿用同一块板的设备树和六个桌面配置文件。[#199 的离线结果](experiments.md#native-test-199)仅覆盖构建、文件更新和回退。锁屏花屏仍待实机验证。

## 检查和升级

从仓库根目录运行。工具独立核对该编号对应的整份清单摘要。

```sh
work="$HOME/opd2515-lab/copy"
delta="$HOME/opd2515-lab/delta"
candidate=200  # 按本次准备的升级包选择编号
python3 -B scripts/transaction-armada-update.py check \
    --workspace "$work" --candidate "$candidate" --delta "$delta"
```

`check` 不写文件。它核对每个新文件的 SHA-256、旧版 EFI 和菜单、板级设备树、旧版桌面脚本、ArmadaOS 标识、旧模块索引、根分区配置格式、五个无线文件的大小，以及新文件和模块目录是否已被占用。目录副本无法证明物理分区的 UUID。可用空间预检只估算文件内容，目录、文件系统分配和记录还需要额外空间。

确认检查通过并记下候选编号后运行以下命令。

```sh
python3 -B scripts/transaction-armada-update.py apply \
    --workspace "$work" --candidate "$candidate" --delta "$delta"
```

`apply` 会重做检查。工具把已校验的旧文件、清单及权限和所有者记录保存在 `$work/.armada-rollback/`，与 `esp/`、`root/` 平级。已有回退目录时拒绝开始下一次更新。工具整体移入新模块目录，逐个替换或增加清单中的文件。读回其他文件并复核旧菜单后才切换菜单，再核对新菜单。只在计划包含 Gamescope 会话时补齐缺少的两个配置目录层级。原来的 EFI、内核、模块和其他系统入口继续保留。工具不清理游戏、应用、机主配置、固件、校准或蓝牙地址。

## 回退

可先移走增量包。使用上一步记下的同一候选编号，保留 `$work/.armada-rollback/` 原样。

```sh
python3 -B scripts/transaction-armada-update.py rollback \
    --workspace "$work" --candidate "$candidate"
```

回退前重新核对清单、备份和已安装的新版文件。发现已改动的内容、权限、额外模块文件或链接时会停止，不强行覆盖。检查通过后先恢复旧菜单，再撤下新增文件和模块目录，恢复旧文件及其权限和所有者。只删除本次创建且仍为空的 Gamescope 目录。确认旧文件和新增路径的状态后才移除回退目录。

## 故障边界和验收

升级发布文件期间发生可捕获的错误时，工具自动尝试撤销本次写入。多文件操作不能保证突然断电、强制终止或再次发生磁盘故障时仍可恢复。若回退本身失败，保留现场和备份，从未改动的原始副本重新演练。不要删除回退目录后强行重跑。

`python3 -B tests/check-armada-update.py` 使用模拟文件检查增量包、历史摘要保护和只读预检。`python3 -B tests/test-armada-transaction.py` 覆盖升级、移走包后回退、菜单切换前后故障、保护旧文件和拒绝异常输入。完整验收还要在真实系统上核对冷启动、回 ColorOS、重启后软件和游戏可用性及回退结果。设备写入遵守[仓库授权要求](../AGENTS.md)，这份演练不包含设备写入步骤。
