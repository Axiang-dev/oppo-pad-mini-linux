# 给 ArmadaOS 选择容量

## 先选空间

这里的容量指 Linux 系统和游戏合计能用的存储空间。8 GB 和 12 GB 是运行内存，不参与分区。下表是兼顾 ColorOS 的经验建议，具体应看实际分区、想装的游戏和 Android 需要保留的数据。

| 配置 | 双系统均衡 | 经常玩大型游戏 |
| --- | ---: | ---: |
| 8+256 | 96 GiB | 128 GiB |
| 12+256 | 96 GiB | 128 GiB |
| 12+512 | 192 GiB | 256 GiB |

还没分区时，先定好总量，再对照[分区准备](first-install.zh-CN.md)。已经划给 Linux 的分区若全部用于系统和游戏，选 `max` 最省事。假如分区已是 150 GiB，仅将文件系统扩至 96 GiB，剩余 54 GiB 仍在 Linux 分区内，ColorOS 无法使用。安装器不会调整分区表。

## 选择生效时间

- [新版 AI 安装助手](agent-install.zh-CN.md)可在**新建** Preview 2 本机包时加入 `--size 96`、其他整数 GiB 或 `--size max`。选 32 保持初始大小。设置随本机包校验并绑定到写入计划。原版安装器、未选容量的 Preview 2 和旧包按下面的手动步骤处理。
- 新开发镜像的构建脚本会保留既有 `/etc/opd2515/first-boot-size`。没有预设的开发镜像沿用 `max`。服务只针对初始 32 GiB 的 ext4，成功后写入完成标记。参数损坏、分区不符或文件系统错误时停止。
- 首启后先用 `systemctl status opd2515-grow.service`、`df -h /` 和 `sudo python3 -I /etc/opd2515/grow-armada.py` 查看结果。服务成功后可能已经退出。后续启动可查 `/var/lib/opd2515-grow/complete`。核对总容量与可用空间时请区分文件系统开销。仅当安装了容量组件时才有这套服务。

安装包里的根文件系统初始为 **32 GiB**。它放在单独的 `armada-root` 分区里。分区有多大，决定了系统最多能用多少空间。8 GiB 交换文件也占用这个空间。

| 你的情况 | 能做什么 |
| --- | --- |
| 分区已有 128 GiB，系统只显示约 32 GiB | 可选 64、96 GiB 等目标。要使用整个现有分区，选择 `max`。 |
| 分区只有 64 GiB，想要 96 GiB | 需要重新规划分区。此工具不会从 ColorOS 划空间。 |
| 原厂设备没有 Armada 分区 | 停在[分区检查](first-install.zh-CN.md)。安装器不能创建分区。 |
| 系统已占满整个分区 | 无法继续扩展。工具不提供缩小或向 ColorOS 归还空间的功能。 |

## 手动操作步骤

扩容工具目前为预览功能。空白 ext4 镜像的 32 到 96 和 192 GiB 两组测试都通过。#188 平板手动扩到约 139.2 GiB，新安装助手的首启自动扩容仍待实测。操作前请备份数据并接好电源。重刷根镜像会覆盖原有数据，并把文件系统恢复到镜像大小。

1. 进入平板的 ArmadaOS 桌面。打开 [grow-armada.py](../scripts/grow-armada.py)，点击右上角的下载按钮，把脚本保存到平板。在文件所在目录打开 Konsole。需要 Python 3 和 e2fsprogs 提供的 `dumpe2fs` 与 `resize2fs`。
2. 先运行下面的只读检查。确认显示的当前大小和分区上限符合预期。

```sh
sudo python3 -I grow-armada.py
```

3. 选择扩容后的**总大小**。例如需要 96 GiB 时运行下面的命令。要用完整个现有分区，把 `96` 换成 `max`。如需其他大小，填写整数 GiB。

```sh
sudo python3 -I grow-armada.py --grow 96
```

4. 查看计划，确定后输入 `GROW`。其他输入取消。运行时保持供电。完成后再次运行只读检查，用 `df -h /` 查看实际剩余空间。系统文件、交换文件及 ext4 元数据都会占空间。

工具只处理本机正在使用的 `armada-root`（`/dev/sda17`），核对设备型号、根挂载、分区标识和文件系统后调用 [resize2fs](https://man7.org/linux/man-pages/man8/resize2fs.8.html)。它不更改 GPT、EFI 或 ColorOS。出现错误时保留输出，停止操作，切勿改用其他设备路径。
