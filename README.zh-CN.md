# OPPO Pad Mini 原生 Linux 移植

**OPD2515 / SM8845P / Molokai 原生 ARM64 Linux 点亮项目**

[English](README.md) | 简体中文

这是一个非官方社区研究项目，与 OPPO、Qualcomm、Armada OS、ROCKNIX 或其他被引用的上游项目没有隶属、背书或官方支持关系。

## 项目概览

本仓库提供 OPPO Pad Mini OPD2515 的 ArmadaOS 构建源码。#184 内核源码在[独立内核仓库](https://github.com/Axiang-dev/oppo-pad-mini-linux-kernel)。系统组装、固件输入和验收步骤见[中文部署与发布清单](docs/armada-deployment-checklist.zh-CN.md)。

一台 OPD2515 已完成独立镜像重建、刷入后整镜像读回校验，以及通过 BDS 在
ColorOS 和 Armada 之间切换。实机已验证桌面、触控、Wi-Fi、扬声器、USB 外设和
8 GiB 交换空间。项目仍处于实验阶段。见[本地安装包构建说明](docs/opd2515-install-preparation.md)和[源码预览版](https://github.com/Axiang-dev/oppo-pad-mini-linux/releases)。

本仓库继续保留早期的 RAM-only 诊断、显示实验和相关记录。

## 支持的设备

| 设备 | 状态 | 已测试软件 | 说明 |
|---|---|---|---|
| OPPO Pad Mini OPD2515 | 实验性 | ColorOS 16，16.0.10.500 CN01 | 一台测试机以 #184 内核启动 ArmadaOS |
| OPPO Pad Mini OPD2516 或其他变体 | 不支持 | 无 | 没有运行时证据，不应在其他型号上使用 |

## 早期诊断基线

下表记录早期 RAM-only 诊断结果，当前真机进度见上文。

| 子系统 | 状态 | 证据边界 |
|---|---|---|
| Bootloader 与可逆测试分区 | Working | 已在测试设备上完成 Fastboot、`boot_b` 写入、重启和恢复 |
| Linux ARM64 启动 | Partial | 已进入 RAM initramfs 和 USB ACM shell，尚无持久发行版启动 |
| 内置显示 | Broken | 固件 splash 可见，原生接管后黑屏 |
| DPU | Partial | LM/INTF CRC 能区分原生蓝、红帧 |
| MIPI DSI / DSC | Partial | 控制器配置合理，尚未证明数据到达面板 |
| 触摸屏 | WIP | GT9966 已在厂商数据中识别，主线上路未验证 |
| Adreno GPU | Blocked | 选定主线的 GPU catalog/GMU 固件路径不完整 |
| OpenGL / Vulkan | Blocked | 依赖 GPU 点亮 |
| USB device console | Partial | ACM 可用，Host 模式和手柄未验证 |
| Wi-Fi / Bluetooth | Not Tested | 尚无主线连接结果 |
| 音频 | Not Tested | 尚无端到端播放和录音结果 |
| 电池、充电、温控 | Not Tested | 厂商保护和电源管理尚未替换验证 |
| 休眠与唤醒 | Not Tested | 尚无重复休眠循环 |
| Armada OS、桌面、Steam | Blocked | 设备尚未进入可用 Linux 用户会话 |

完整状态矩阵和升级规则见 [docs/status.md](docs/status.md)。

## 硬件摘要

| 部件 | 已观察目标 |
|---|---|
| SoC | Qualcomm SM8845P，厂商平台名 `canoe`，上游家族 Molokai |
| GPU | Adreno 829，厂商 generation 8.9.0 |
| 存储 | Qualcomm UFS host |
| 显示 | 1680 x 2520 command-mode MIPI DSI，XN254 面板 |
| DPU / DSI | SDE/DPU D10，DSI v2.10，PHY v7.2，四 lane |
| DSC | DSC 1.2，8 bpp，每行两个 840 x 24 slice |
| 触摸 | 厂商数据中的 Goodix GT9966 |
| 无线 | 厂商数据中的 WCN7750 家族集成 |
| 音频 | 厂商数据中的两颗 TFA98xx 放大器 |

## 当前限制

- 已验证的是一台 OPD2515 及其现有 BDS 双启动布局。
- 本机安装镜像包含原厂固件和设备专用数据，公开安装流程需从使用者自己的设备读取。
- SUPERVOOC 快充，以及部分游戏和 Vulkan 环境仍需验证。

## 构建入口

ArmadaOS 桌面版使用独立内核仓库的 #184。带固件采集、EFI 和根镜像组装的入口见
[本地安装包构建说明](docs/opd2515-install-preparation.md)。

早期 RAM-only 诊断使用 Linux commit `6a876df4686788cd39128b62d7fcbff62f39278f`。

```sh
./scripts/setup.sh
./scripts/fetch-sources.sh
./scripts/build-kernel.sh
```

本地还持有合法原厂 `boot_b` 时，可以调用打包脚本：

```sh
./scripts/build-image.sh \
  --stock /path/to/stock-boot_b.img \
  --kernel artifacts/Image \
  --dtb artifacts/molokai-oppo-opd2515-diag.dtb
```

构建前阅读 [docs/building.md](docs/building.md)，设备测试前阅读 [docs/installation.md](docs/installation.md) 和 [docs/recovery.md](docs/recovery.md)。

## 安装与恢复

已配置 BDS 和 Armada 分区的 OPD2515 可按[本地安装包构建说明](docs/opd2515-install-preparation.md)
准备候选包。首次安装 BDS 与分区的公开流程仍待验证。早期诊断的 `boot_b` 方案见
[恢复说明](docs/recovery.md)。

## 早期点亮路线图

1. 完成 DPU INTF 之后的 DSI command、DSC、lane/PHY 和 XN254 可见输出验证。
2. 完成亮度、熄屏/亮屏、电源时序和冷启动回归。
3. 建立最小持久 ARM64 userspace 和触摸输入。
4. 通过已审查的主线接口启用 Adreno GPU、OpenGL 和 Vulkan。
5. 完成 Wi-Fi、蓝牙、音频、USB Host、电池、充电、温控和休眠。
6. 在硬件基础稳定后接入 Armada OS、Steam Game Mode、Gamescope、FEX 和 Proton。

## 贡献与许可

实验必须区分实机事实、已排除项、源码推测和未验证假设，一次只改变一个行为变量。原始日志、照片、固件和备份保留在仓库外，公开报告必须去除设备唯一标识。

原始仓库代码默认使用 GPL-2.0-only，内核派生代码保留其上游许可证和版权。详见 [LICENSE](LICENSE)、[NOTICE](NOTICE)、[CONTRIBUTING.md](CONTRIBUTING.md) 和 [docs/sources.md](docs/sources.md)。

## 风险提示

写入实验镜像可能导致设备无法启动、数据损坏或暂时无法恢复。本项目不保证另一台 OPD2515 具有相同启动链、面板、固件或分区布局，也不提供生产级刷机或恢复保证。
