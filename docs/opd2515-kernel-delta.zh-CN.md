# OPD2515 内核 #188 与上游的差异清单

[维护计划](opd2515-upstream-plan.zh-CN.md) · [内核工作分支](https://github.com/Axiang-dev/oppo-pad-mini-linux-kernel/tree/port/opd2515-armada-alignment) · [完整差异](https://github.com/Axiang-dev/oppo-pad-mini-linux-kernel/compare/6a876df4686788cd39128b62d7fcbff62f39278f...378ab7b763d177058c4a6f28c233898bbc04b40d)

## 本轮进度

[第一批清理](https://github.com/Axiang-dev/oppo-pad-mini-linux-kernel/commit/999c9111568fe913c623651abf56181430ee34e2)恢复了下表中“仅空白差异”和“UFS 原有调用”共五个文件的高通原文，相比同一基线还剩 **111 个差异文件**。这 111 个文件包含必要的板级适配。下表固定为清理前的 #188，供后续比较。[编译证据](experiments.md#first-kernel-cleanup-on-the-alignment-branch)

[第二批清理](https://github.com/Axiang-dev/oppo-pad-mini-linux-kernel/commit/2c2805a99389c169be776fc6200a1ce0e3fc7415)移除了 74 个早期屏幕日志调用，恢复了 `bcm-voter.c` 和 `rpmh-rsc.c` 的高通原文。保留本板启动时的互连处理、超时保护与固件 QoS 设置。当时相比基线还剩 **109 个差异文件**。[三种配置的编译记录](experiments.md#interconnect-trace-cleanup)

[#196 显示清理](experiments.md#native-test-196)按下方原始 116 个路径逐一比对，有 **12 个** 已与高通基线一致或同为不存在，还有 104 个原始路径存在差异。另有 31 个后续新增或修改的路径，整棵树相对高通基线共 135 个差异文件。这个数量包括文档、构建工具和机型支持，不能用它计数故障。

### 运行时依赖与显示组件

- GPU 负载有明确调用方。[服务配置](../armada/device-config/90-opd2515-adreno.conf)检查 `/sys/class/devfreq/3d00000.gpu/load`，[监视器插件](../armada/system-monitor/AdrenoGpuPlugin.cpp)读取该值和频率。改为通用采样方案前，要同时验证空闲、负载和休眠后的显示，也要排除采样唤醒 GPU。
- [显示组件匹配](https://github.com/Axiang-dev/oppo-pad-mini-linux-kernel/blob/378ab7b763d177058c4a6f28c233898bbc04b40d/drivers/gpu/drm/msm/msm_drv.c#L992-L1036)会跳过未启用的接口。已核对 #188 启动包的 NativeRadio.dtb。DPU 含一条到已启用 DSI0 的链路，DSI1 关闭。本机正常显示路径预期能找到组件。#195 上显示控制器已绑定 DSI0 和 GPU。#196 恢复通用组件框架、命令模式编码器及两个头文件，移除诊断中断。设备树检查要求显示控制器、DSI 和内屏双向连接，单屏压缩及两项行号设置只对 OPD2515 生效。实机冷启和唤醒仍待确认。

## 以哪个版本为准

1. 从 Linux v7.4-rc1 到高通 for-next 基线 `6a876df4` 已有 317 个提交和 248 个差异文件，含面向后续版本的改动。
2. 从高通基线到 #188 的 `378ab7b7` 有 21 个提交，新增 38 个文件、修改 78 个。新增 37,579 行、删除 171 行。仅两个 defconfig、验证用 DTS 和 WCN7750 补丁就占新增行中的 27,399 行。文件清单不能证明某段代码编进了镜像或在实机执行。
3. [正式 v7.4 和高通基线](https://github.com/Axiang-dev/oppo-pad-mini-linux-kernel/compare/87b69755cfd30f028f8f8822a7f1ea88036f7d88...6a876df4686788cd39128b62d7fcbff62f39278f) 已分叉。GitHub 比较显示正式版独有 5,824 个提交，高通基线独有 305 个。升级前要核对高通依赖，不能只搬这 116 个文件。
4. 还要对照 Armada 的[锁定版补丁序列](https://github.com/armada-os/armada/blob/dfed5d61e344c473c6e3c654f4090d7f618f3a5a/packages/kernel/patches/series)和[另一版补丁序列](https://github.com/armada-os/armada/blob/5fe5bafb3743eef51ed72998622ef484412b497c/packages/kernel/patches/series)。系统仓库的 EFI、早期启动和桌面服务另算。

## 第一轮结论

- **启动和诊断。** [内核编译脚本](https://github.com/Axiang-dev/oppo-pad-mini-linux-kernel/blob/378ab7b763d177058c4a6f28c233898bbc04b40d/tools/opd2515/build-ci.sh)和[系统编译脚本](../armada/early-boot/build-locked-kernel.sh)都要求打开 ICC_BOOT_QUIRKS、关闭 VISUAL_ENTRY。#188 defconfig 也关闭 EARLY_LOG 和 PERSISTENT_LOG。内核分支已纠正[编译说明](https://github.com/Axiang-dev/oppo-pad-mini-linux-kernel/commit/e0dcb039a3d8b0a3275910dfb425db977961c736)。
- **无线。** 两版 Armada 都有 Wi-Fi 补丁 1157–1161 和 1183、蓝牙补丁 1166。比较文件，1157、1158、1159、1166 字节有变化，1160、1161、1183 一致。应比较应用后的代码和基线，不能单凭补丁名删掉 [stage-external.sh](https://github.com/Axiang-dev/oppo-pad-mini-linux-kernel/blob/378ab7b763d177058c4a6f28c233898bbc04b40d/tools/opd2515/stage-external.sh) 生成的模块。
- **板级差异。** [1166](https://github.com/armada-os/armada/blob/dfed5d61e344c473c6e3c654f4090d7f618f3a5a/packages/kernel/patches/1166-Bluetooth-qca-add-WCN7750-support.patch) 的供电表有 8 项，[本机驱动](https://github.com/Axiang-dev/oppo-pad-mini-linux-kernel/blob/378ab7b763d177058c4a6f28c233898bbc04b40d/drivers/bluetooth/hci_qca.c#L2224-L2236)有 6 项。这里数的是驱动表项，实际走线还要核对设备树。保留[蓝牙休眠中断处理](https://github.com/Axiang-dev/oppo-pad-mini-linux-kernel/commit/6a01831b7fd7)。
- **USB。** 上游 [0519](https://github.com/armada-os/armada/blob/dfed5d61e344c473c6e3c654f4090d7f618f3a5a/packages/kernel/patches/0519-usb-typec-ucsi-clear-USB-role.patch)处理只充电设备留下的旧数据角色。[本机 CID 重试](https://github.com/Axiang-dev/oppo-pad-mini-linux-kernel/commit/54b438a9cd117b42ba7206d1fce18083b9506f90)处理插头检测延迟。保留供电与温度判断。[模块加载脚本](../armada/device-config/opd2515-usb-otg-load)优先用新开关，旧参数供旧内核兼容。
- **清理候选。** 四处仅空行变化。另有 `ufs-qcom.c` 接收时钟设置结果的 `setup_ret` 在 #188 没有后续读取。本轮已经对照编译并保留时钟调用。显示组件和 `devfreq.c` 的审查结果见上。

## 复查命令

在包含两端提交和标签的完整内核仓库执行。浅克隆的提交计数可能不完整。

```bash
base=6a876df4686788cd39128b62d7fcbff62f39278f
head=378ab7b763d177058c4a6f28c233898bbc04b40d
git rev-list --count v7.4-rc1.."$base"
git rev-list --count "$base".."$head"
git diff --no-renames --name-status "$base" "$head" | cut -f1 | sort | uniq -c
git diff --no-renames --numstat "$base" "$head"
git diff -w --ignore-blank-lines --numstat "$base" "$head" | wc -l
comm -12 <(git diff --name-only v7.4-rc1 "$base" | sort) <(git diff --name-only "$base" "$head" | sort)
```

## 按主要用途分类

| 归属 | 文件 | 新增行 | 删除行 | 审查与保留条件 |
| --- | ---: | ---: | ---: | --- |
| 构建和说明 | 5 | 184 | 0 | 对齐上游构建入口。保留外部模块、#188 配置断言和内核与系统的版本配对。 |
| 绑定和接口定义 | 12 | 203 | 4 | 先查相应设备树与驱动引用。已有上游定义时核对取值和兼容字符串。 |
| 板级设备树和配置 | 8 | 22925 | 2 | 核对实际装载的 DTB。分清 OPPO、其他开发板与参考配置，按构建脚本追溯输入。 |
| 早期启动、诊断和日志 | 17 | 1147 | 5 | 区分启动所需的内存处理与关闭的探针。检查条件编译和仍在通用路径的调用。 |
| 共享框架 | 2 | 36 | 0 | 重点审查跨机型行为。先查空组件匹配的调用方和负载采样的消费者。 |
| 显示、GPU 和触摸 | 22 | 1477 | 82 | 分开验证 Adreno、DSI、DSC、面板、启动画面和 HBP。睡醒花屏仍需复现。 |
| 时钟、互连、内存与平台 | 17 | 2047 | 10 | 核对基线依赖。保留 ICC 启动修正和 DSP、电源路径，逐项缩小适用范围。 |
| 电池、监测和温控 | 6 | 270 | 56 | 先查单位、方向和传感器来源。禁止照搬掌机的充电或散热参数。 |
| 无线和蓝牙串口 | 5 | 6382 | 1 | 对照上游无线补丁和本板供电。保留唤醒 IRQ 修复，逐次核验重连。 |
| USB 和 PHY | 5 | 657 | 1 | 保留 CID 重试、角色超时和供电保护。通用 UCSI 修复需要独立验证。 |
| 声音 | 12 | 2247 | 0 | 跟踪从上游源码组装模块的过程，核对固件、校准和服务依赖。 |
| UFS 原有调用 | 1 | 3 | 5 | 检查残留的返回值变量。清理时必须保留原有时钟调用及顺序。 |
| 仅空白差异 | 4 | 1 | 5 | 后续按原始基线单独清理，核对生成物。不能把这一组当成功能修复。 |

### 11 个两段历史都改过的文件

这些路径应当优先做三方对照。重叠只表示同一个文件在两段历史中都变过，尚未证明有冲突。

- `Documentation/devicetree/bindings/arm/qcom.yaml`
- `arch/arm64/boot/dts/qcom/Makefile`
- `arch/arm64/boot/dts/qcom/kaanapali.dtsi`
- `drivers/clk/qcom/Kconfig`
- `drivers/clk/qcom/gcc-kaanapali.c`
- `drivers/remoteproc/qcom_q6v5_pas.c`
- `drivers/soc/qcom/qcom_pd_mapper.c`
- `drivers/soc/qcom/rpmh-rsc.c`
- `drivers/soc/qcom/socinfo.c`
- `drivers/soc/qcom/ubwc_config.c`
- `include/dt-bindings/arm/qcom,ids.h`

初查这 11 个文件的本地改动包括以下四组。

- 机型和编号。qcom.yaml、DTS Makefile、socinfo.c 和 ids.h 包含机型入口和 SM8845 编号 685。换基线时核对编号与兼容字符串。
- 显示和时钟。kaanapali.dtsi 增加 DSI1，时钟 Kconfig 更新支持说明，gcc-kaanapali.c 增加时钟定义，ubwc_config.c 让 Molokai 选用 ubwc_6_0_hbb16。需用实际 DTB 核对依赖。
- 无线和 DSP。qcom_q6v5_pas.c 增加 alor-wpss-pas，qcom_pd_mapper.c 复用 kaanapali 的域表。换基线前验证固件加载、无线和音频。
- 电源。rpmh-rsc.c 有诊断调用。先检查条件编译结果，避免误删同时使用的互连逻辑。

### 全部 116 个文件

以下按主要用途各列一次。跨模块依赖另看对应调用方。

<details>
<summary>构建和说明（5）</summary>

```text
.github/workflows/opd2515-kernel.yml
README
tools/opd2515/README.md
tools/opd2515/build-ci.sh
tools/opd2515/stage-external.sh
```

</details>

<details>
<summary>绑定和接口定义（12）</summary>

```text
Documentation/devicetree/bindings/arm/qcom-soc.yaml
Documentation/devicetree/bindings/arm/qcom.yaml
Documentation/devicetree/bindings/clock/qcom,sm8450-gpucc.yaml
Documentation/devicetree/bindings/display/msm/gmu.yaml
Documentation/devicetree/bindings/iio/adc/qcom,spmi-adc5-gen3.yaml
Documentation/devicetree/bindings/interrupt-controller/qcom,pdc.yaml
Documentation/devicetree/bindings/phy/qcom,m31-eusb2-phy.yaml
Documentation/devicetree/bindings/phy/qcom,snps-eusb2-repeater.yaml
Documentation/devicetree/bindings/pinctrl/qcom,molokai-tlmm.yaml
Documentation/devicetree/bindings/soc/qcom/qcom,pmic-glink.yaml
include/dt-bindings/arm/qcom,ids.h
include/dt-bindings/clock/qcom,kaanapali-gcc.h
```

</details>

<details>
<summary>板级设备树和配置（8）</summary>

```text
arch/arm64/boot/dts/qcom/Makefile
arch/arm64/boot/dts/qcom/kaanapali.dtsi
arch/arm64/boot/dts/qcom/molokai-motorola-vantage.dts
arch/arm64/boot/dts/qcom/molokai-oppo-ivy.dts
arch/arm64/boot/dts/qcom/molokai.dtsi
arch/arm64/configs/opd2515_defconfig
arch/arm64/configs/oppo_ivy_defconfig
tools/opd2515/verified-board.dts
```

</details>

<details>
<summary>早期启动、诊断和日志（17）</summary>

```text
arch/arm64/Kconfig
arch/arm64/kernel/Makefile
arch/arm64/kernel/builtin_fdt.S
arch/arm64/kernel/opd2515_early_log.c
arch/arm64/kernel/opd2515_early_ring.h
arch/arm64/kernel/opd2515_fdt_memory.h
arch/arm64/kernel/opd2515_visual_probe.c
arch/arm64/kernel/process.c
arch/arm64/kernel/setup.c
arch/arm64/kernel/traps.c
fs/pstore/ram.c
include/linux/opd2515_persist_log.h
init/Kconfig
init/Makefile
init/main.c
init/opd2515_persist_log.c
kernel/panic.c
```

</details>

<details>
<summary>共享框架（2）</summary>

```text
drivers/base/component.c
drivers/devfreq/devfreq.c
```

</details>

<details>
<summary>显示、GPU 和触摸（22）</summary>

```text
drivers/gpu/drm/drm_panel.c
drivers/gpu/drm/msm/adreno/a6xx_gmu.c
drivers/gpu/drm/msm/adreno/a8xx_catalog.c
drivers/gpu/drm/msm/adreno/adreno_gpu.h
drivers/gpu/drm/msm/disp/dpu1/dpu_encoder.c
drivers/gpu/drm/msm/disp/dpu1/dpu_encoder_phys.h
drivers/gpu/drm/msm/disp/dpu1/dpu_encoder_phys_cmd.c
drivers/gpu/drm/msm/disp/dpu1/dpu_hw_ctl.c
drivers/gpu/drm/msm/disp/dpu1/dpu_hw_dsc_1_2.c
drivers/gpu/drm/msm/disp/dpu1/dpu_hw_intf.c
drivers/gpu/drm/msm/disp/dpu1/dpu_hw_mdss.h
drivers/gpu/drm/msm/dsi/dsi_host.c
drivers/gpu/drm/msm/dsi/phy/dsi_phy_7nm.c
drivers/gpu/drm/msm/msm_atomic.c
drivers/gpu/drm/panel/panel-novatek-nt37801-xn254-init.h
drivers/gpu/drm/panel/panel-novatek-nt37801.c
drivers/input/touchscreen/goodix_berlin_core.c
drivers/input/touchscreen/goodix_berlin_hbp.h
drivers/input/touchscreen/goodix_berlin_spi.c
drivers/staging/opd2515/splash/Makefile
drivers/staging/opd2515/splash/opd2515_splashfb.c
include/drm/drm_panel.h
```

</details>

<details>
<summary>时钟、互连、内存与平台（17）</summary>

```text
drivers/clk/qcom/Kconfig
drivers/clk/qcom/gcc-kaanapali.c
drivers/clk/qcom/gpucc-kaanapali.c
drivers/interconnect/qcom/bcm-voter.c
drivers/interconnect/qcom/icc-rpmh.c
drivers/iommu/arm/arm-smmu/arm-smmu-qcom.c
drivers/pinctrl/qcom/Kconfig.msm
drivers/pinctrl/qcom/Makefile
drivers/pinctrl/qcom/pinctrl-molokai.c
drivers/remoteproc/qcom_q6v5_pas.c
drivers/soc/qcom/pmic_glink.c
drivers/soc/qcom/qcom_pd_mapper.c
drivers/soc/qcom/rpmh-rsc.c
drivers/soc/qcom/rpmh.c
drivers/soc/qcom/socinfo.c
drivers/soc/qcom/ubwc_config.c
include/linux/opd2515_icc_trace.h
```

</details>

<details>
<summary>电池、监测和温控（6）</summary>

```text
drivers/iio/adc/qcom-spmi-adc5-gen3.c
drivers/iio/adc/qcom-vadc-common.c
drivers/power/supply/qcom_battmgr.c
drivers/thermal/qcom/qcom-spmi-adc-tm5-gen3.c
include/linux/iio/adc/qcom-adc5-gen3-common.h
include/linux/iio/adc/qcom-vadc-common.h
```

</details>

<details>
<summary>无线和蓝牙串口（5）</summary>

```text
drivers/bluetooth/btqca.c
drivers/bluetooth/btqca.h
drivers/bluetooth/hci_qca.c
drivers/tty/serial/qcom_geni_serial.c
tools/opd2515/wcn7750.patch
```

</details>

<details>
<summary>USB 和 PHY（5）</summary>

```text
drivers/phy/qualcomm/phy-qcom-eusb2-repeater.c
drivers/phy/qualcomm/phy-qcom-m31-eusb2.c
drivers/usb/dwc3/dwc3-qcom.c
drivers/usb/typec/ucsi/ucsi-opd2515-otg.h
drivers/usb/typec/ucsi/ucsi_glink.c
```

</details>

<details>
<summary>声音（12）</summary>

```text
drivers/staging/opd2515/speaker-amdb/Makefile
drivers/staging/opd2515/speaker-amdb/opd2515-speaker-amdb.c
drivers/staging/opd2515/speaker-apm/Makefile
drivers/staging/opd2515/speaker-apm/opd-alsa-rx-graft.h
drivers/staging/opd2515/speaker-apm/speaker-alsa-rx-graft.inc
drivers/staging/opd2515/speaker-card/Makefile
drivers/staging/opd2515/speaker-card/opd2515-speaker-card-probe.c
drivers/staging/opd2515/speaker-fe/Makefile
drivers/staging/opd2515/speaker-id/Makefile
drivers/staging/opd2515/speaker-id/opd2515-speaker-id.c
drivers/staging/opd2515/speaker-lpass/Makefile
tools/opd2515/speaker-feedback.patch
```

</details>

<details>
<summary>UFS 原有调用（1）</summary>

```text
drivers/ufs/host/ufs-qcom.c
```

</details>

<details>
<summary>仅空白差异（4）</summary>

```text
drivers/phy/qualcomm/phy-qcom-qmp-ufs.c
drivers/ufs/core/ufshcd.c
drivers/ufs/host/ufshcd-pltfrm.c
kernel/cgroup/cpuset.c
```

</details>
