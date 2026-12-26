# 给 ArmadaOS 选择容量

测试分支构建的镜像首次启动时会将初始 32 GiB 的 ext4 扩展到已有 armada-root 分区大小。不会更改分区表，已手动扩到其他大小的文件系统保持原样。下面的手动步骤适用于 Preview 2。

安装包里的根文件系统初始为 **32 GiB**。它放在单独的 `armada-root` 分区里。分区有多大，决定了系统最多能用多少空间。8 GiB 交换文件也占用这个空间。

| 你的情况 | 能做什么 |
| --- | --- |
| 分区已有 128 GiB，系统只显示约 32 GiB | 可选 64、96 GiB 等目标。要使用整个现有分区，选择 `max`。 |
| 分区只有 64 GiB，想要 96 GiB | 需要重新规划分区。此工具不会从 ColorOS 划空间。 |
| 原厂设备没有 Armada 分区 | 停在[分区检查](first-install.zh-CN.md)。安装器不能创建分区。 |
| 系统已占满整个分区 | 无法继续扩展。工具不提供缩小或向 ColorOS 归还空间的功能。 |

## 操作步骤

扩容工具目前为预览功能。电脑上的 ext4 镜像已从 32 GiB 扩到 96 GiB。操作前请备份数据并接好电源。重刷根镜像会覆盖原有数据，并把文件系统恢复到镜像大小。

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
