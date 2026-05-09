# 行人轨迹实时预测系统

这是答辩用的精简运行版项目。主线可以概括为：

```text
PyQt5界面选择视频
  -> YOLO检测每一帧中的行人
  -> DeepSORT为同一个行人分配稳定ID
  -> 根据历史轨迹点外推未来位置
  -> 在界面中实时显示检测框、历史轨迹和预测轨迹
```

## 快速运行

默认账号：

```text
账号：abc
密码：123
```

命令行运行：

```bash
python3 ui.py
```

macOS 双击运行：

```text
启动_mac.command
```

如果提示缺少依赖，先运行：

```text
安装依赖_mac.command
```

如果是 PyTorch / libtorch 版本冲突，运行：

```text
修复_pytorch.command
```

## 答辩讲法

1. `ui.py` 是系统界面和主流程入口，负责登录、选择视频、启动预测线程和显示结果。
2. `detector_CPU.py` 是检测模块，加载 `weights/output_of_small_target_detection.pt`，只保留 `person` 类检测结果。
3. `tracker.py` 是跟踪模块，把检测框交给 DeepSORT，得到每个行人的跟踪 ID。
4. `deep_sort/` 是 DeepSORT 算法实现，负责特征提取、卡尔曼滤波、轨迹匹配和 ID 管理。
5. `models/` 和 `utils/` 是 YOLO 推理所需的模型结构与工具函数。
6. `video/`、`weights/`、`template/`、`user/` 是运行资源：示例视频、模型权重、界面图片和登录账号。

更完整的逐文件说明见 `文件使用说明.md`。
