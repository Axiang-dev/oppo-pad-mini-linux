# OPD2515 ArmadaOS 部署与发布清单

内核 #184 与基础系统版本固定在[构建锁定文件](../armada/opd2515-build.lock.json)。一台 OPD2515 已通过独立构建、安装读回和 ColorOS ↔ Armada 双向启动验证。公开版安装流程见[Windows 安装指南](opd2515-user-install.zh-CN.md)，构建维护见[安装包构建](opd2515-install-preparation.md)。

## Rootfs Preview 2 发行验收

- [公开版](https://github.com/Axiang-dev/oppo-pad-mini-linux/releases/tag/opd2515-rootfs-preview2)使用同一套云端分卷和配套启动附件。真机安装通过了 32 GiB 根分区完整读回、设备固件层和 EFI 文件核对。
- 用户确认桌面触控、内置扬声器和蓝牙鼠标正常。USB 集线器上的键鼠可用，直接拔下集线器再插回后也可用。 [实装记录](experiments.md#armadaos-installer-build-verification)
- 安装器从目标 ColorOS 取得固件、扬声器校准和本机蓝牙地址，生成本机专用输入。纯 ArmadaOS 单系统安装和原厂分区初始化需另行实现。

## 两个仓库

| 仓库 | 内容 | 当前进度 |
| --- | --- | --- |
| [独立内核](https://github.com/Axiang-dev/oppo-pad-mini-linux-kernel) | Linux 源码、设备树、驱动、内核配置和编译工作流 | 已通过 GitHub Actions 编译。同一提交重建的 #184 已在真机启动。 |
| [ArmadaOS 主项目](https://github.com/Axiang-dev/oppo-pad-mini-linux) | 基础系统版本锁、设备配置、EFI 和 initramfs 构建、固件获取、安装与恢复 | 已在 GitHub ARM64 runner 生成通用 rootfs，启动附件按版本锁核对。 |

## 历史 Runtime 入口的安装与双系统验收

从目标机 ColorOS 采集固件、蓝牙地址和扬声器校准后，本地重建的 #184 启动包
与根镜像已写入。根分区完整读回 32 GiB，SHA-256 和 ext4 检查通过。
Runtime EFI 与内核镜像在卸载、重挂后读回一致。
用户确认进入桌面，USB、Wi-Fi、蓝牙、音量键、短按电源键锁屏和亮度调节均可用。
同一组合已通过拔线冷启动。接回电脑后，COM20 读到 #184、10.38 GiB 物理内存、
8 GiB Swap 和挂载于 `/dev/sda17` 的 ext4 根文件系统。首次串口写入曾超时，
后续已恢复，触发条件待确认。
同一组合通过 Armada → ColorOS → Armada 往返，Runtime 入口未报 CRC 错误。
回到桌面后，COM20 再次确认内核、内存和 Swap，扬声器与蓝牙地址服务均为 active。

## 内核和基础 rootfs 之外的部署项目

| 项目 | 需要部署 | 验证情况与缺项 |
| --- | --- | --- |
| EFI 和启动环境 | 配套 EFI、内核镜像、DTB、initramfs。启动环境包含显示、触控、Wi-Fi 和扬声器辅助组件，并负责定位 Armada 根分区。 | EFI 源码和构建入口已接入主项目。新组合已通过启动文件读回、拔线冷启动和桌面检查。 |
| 内核模块 | 安装与 Image 匹配的模块和依赖索引，涵盖树内、额外设备和内嵌模块。 | #184 的树内模块已装入干净 rootfs，本地构建入口产出供系统组装的模块包和校验文件。GitHub CI 已独立编译内核。 |
| 硬件固件 | 按清单获取和校验 Adreno、Goodix、Wi-Fi、蓝牙、音频 DSP 所需文件，放进相应的 initramfs 或持久 rootfs。 | ColorOS 采集和本机镜像组装已接入构建脚本。桌面、触控、Wi-Fi 和 Adreno 829 已在真机工作。 |
| 内置扬声器 | 随启动包保留扬声器服务、拓扑、ALSA 配置及运行库。把 58 个 ADSP 文件安装到持久 rootfs，由[部署脚本](../armada/stage-opd2515-adsp.sh)校验。 | 测试机离线补齐固件并重启后，用户确认实际播放正常。独立重建镜像已通过整包安装，用户确认扬声器正常。 |
| 蓝牙 | 预装蓝牙初始化脚本和 systemd 服务。安装前从目标平板的 ColorOS 取得该机的出厂蓝牙地址，写进目标 rootfs 的 `etc/opd2515/bluetooth-address`，权限 `0600`。 | 测试机恢复本机地址后，控制器已通电、可配对。本地安装准备脚本已从 ColorOS 实测读取本机蓝牙地址。 |
| USB 和外设 | OTG 角色切换、睡眠保护、电量遥测及 Xbox/XInput、PlayStation 服务。OPD2515 开机跳过内置手柄类型初始化。 | [模块和服务部署脚本](../armada/stage-opd2515-modules.sh)已在主项目。干净安装实测集线器上的手柄、键盘、鼠标正常。跳过规则经重启验证，InputPlumber 仍运行，用户复测外接手柄按键与摇杆通过。最终镜像需复测睡眠唤醒后的 USB 恢复。 |
| 中英文输入 | [输入法部署脚本](../armada/stage-opd2515-input.sh)启用 Plasma 触屏键盘和实体键盘 Fcitx 切换。固定 RPM 版本、哈希及验证方式，安排首次开机校时。 | 校时后确认拼音包已安装。新镜像仍需首启自动校时及触屏、实体键盘双路实测。 |
| 系统监视器 | 安装 Adreno 传感器插件和 Plasma 用户服务配置，从内核现有接口读取 GPU 负载及频率。CPU、物理内存、Swap 继续使用 KDE 的传感器和页面。 | 插件源码和部署步骤已接入打包入口。当前真机确认四项均显示，拖动窗口时 GPU 占用会上升。这项监视器确认来自早期安装版本。 |
| 电源键 | 写入 Plasma PowerDevil 的交流电、用电池、低电量三档配置，实现短按锁屏并熄屏、再按亮屏。 | 已纳入镜像，用户已在重新安装后确认短按锁屏可用。 |
| Swap 和开关机 | 通过 [Swap 部署脚本](../armada/stage-opd2515-swap.sh)启用 8 GiB 文件 Swap，并取消不存在的 `/dev/zram0` 等待。单独核对 SteamOS Manager 超时。 | 首轮干净安装的系统启动约 94 秒。恢复 Swap 后为 27.3 秒，跳过内置手柄类型设置后为 11.8 秒。关机耗时仍待单独测量。 |
| Steam 桌面版 | 运行 Steam 和用户自己的游戏库。 | 早期真机桌面上，《WRC 9》和《欧洲卡车模拟 2》都进入游戏，《WRC 9》完成一趟赛道。云端候选的默认 Vulkan 用户态、游戏性能及兼容性仍需复测。 |

固件输入按[固件政策](../firmware/README.md)处理。公共仓库记录来源、文件名、版本和校验方法。本机出厂蓝牙地址、设备标识、原厂备份和其他私有输入由用户自行保管。

## 安装流程与历史对照

1. **独立构建入口**。[从源码打包](opd2515-install-preparation.md)已串起 ColorOS 采集、内核与 EFI 重建、固定 OCI 基础镜像、设备配置和镜像校验。首次安装 BDS 与准备分区的流程仍待验证。
2. **安装前检查与本机数据迁移**。已有布局的安装工具检查型号、分区、出厂蓝牙地址、容量和回退文件。首次迁移原厂用户数据、建分区与安装 BDS 的流程仍需验证。
3. **可续传、可读回的安装工具**。最新版 Windows 安装器从 ColorOS 完成了中断续传、32 GiB 根镜像写入和完整读回校验，并在已有 ESP 上创建了 `EFI/Armada`。安装后 ColorOS 正常启动。[安装指南](opd2515-user-install.zh-CN.md)
4. **从全新安装开始回归**。用户确认 `NativeArmadaLocal` 能进入桌面，触控和内置扬声器正常。后续复测中，拔线冷启动、蓝牙配对和返回 ColorOS 均通过。本条是较早本地组合的记录。公开版实装结果见本页开头。
5. **Preview 1 历史结果**。当时的公开分卷在一台 OPD2515 上完成安装与读回。该版的桌面、触控和 Wi-Fi 可用，蓝牙及 USB 集线器键鼠在当次测试中失败。详见[实装记录](experiments.md#armadaos-installer-build-verification)。

## 发行记录

- 真机验证使用的根镜像和启动负载含从目标机取得的固件或设备数据。公开构建材料应由使用者在本机生成这些文件。
- [Armada 上游](https://github.com/armada-os/armada/blob/dfed5d61e344c473c6e3c654f4090d7f618f3a5a/build_files/30-install-steam-session.sh)已预装 ARM64 Steam 客户端。Rootfs Preview 1 保留客户端。各组件适用各自的许可条款。[许可依据](../firmware/README.md)
- [云端发行构建](https://github.com/Axiang-dev/oppo-pad-mini-linux/actions/runs/50667014877)为 [Rootfs Preview 1](https://github.com/Axiang-dev/oppo-pad-mini-linux/releases/tag/opd2515-rootfs-preview1) 生成四卷镜像、五个启动及适配文件和六个校验与构建文件，15 个附件摘要均已核对。
- 新候选从安装目标取得 Armada 根分区 GPT 标识，启动时核对分区名、GPT 标识和根文件系统 UUID。安装脚本在写入前也核对目标标识。
- 新候选默认禁用 USB 串口的 root 调试 shell，包括启动失败路径。独立入口 `NativeGh184Public.efi` 已通过 EFI 读回校验和拔线冷启动。接回电脑后 COM20 已枚举，写入超时且未收到提示符。用户在桌面实测 `opd2515-armada-console.service` 与 `serial-getty@ttyGS0.service` 均显示 `masked-runtime`，确认这次启动已屏蔽两个服务。

## 磁盘容量

初始 ext4 文件系统为 32 GiB。分区较大时可按[容量指南](storage.zh-CN.md)扩展。该工具已通过电脑端模拟检查，平板在线扩展仍待实测。

## 后续功能研究

- 快充仍需用同一个原配充电器和线材与 ColorOS 对照。
- 测试机当前可用物理内存约 10.38 GiB。剩余保留区单列研究，235 MiB 基带相关区域暂缓。
- 更多 Steam 游戏的兼容性、长时间电池睡眠及功耗仍需验证。
- 干净安装的默认 Freedreno Vulkan 驱动在一次对照中未识别 Adreno 829，需要复核已验证的 Turnip 用户态部署。KDE 监视器读取的是内核 GPU 传感器，两者分别验收。

## Preview 1 的 USB 集线器故障记录

- **适用版本** · OPD2515 的 Rootfs Preview 1，#184 基础内核，`NativeArmadaLocal.efi`。故障时集线器键鼠同时失效，同一套外设在 ColorOS 可用。
- **复现** · 集线器工作时拔下，等约 10 秒，保持同一插头方向接回。失败那次收到了固件事件 `0x53`，没有后续 OTG 请求 `0x50`。Type-C 无对端，OTG 供电指示为 0，xHCI 未枚举外设。
- **临时恢复** · 拔下集线器，先直连电脑，等到识别或约 10 秒。拔掉电脑线后等约 5 秒，再接集线器。实测恢复时，先后出现 `0x50`、主机角色、固件供电确认和键鼠枚举。用户确认实际输入可用。
- **诊断和回退** · `ucsi_glink` 记录 Type-C 角色和 OTG 请求，`pmic_glink` 记录固件通知事件值。两者均为临时日志模块。恢复 UCSI 原加载脚本，并移除额外的 GLINK modprobe 覆盖配置，重启后会重新使用发行版自带模块。具体路径和验收条件见[实验记录](experiments.md#armadaos-installer-build-verification)。
- **后续版本** · Preview 2 已验证桌面下键鼠可用且集线器拔插后恢复。带集线器开机及电脑直连睡眠恢复的对照来自测试版本，见[实验记录](experiments.md#armadaos-installer-build-verification)。
