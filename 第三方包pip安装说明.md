# 第三方包 pip 安装说明

本项目入口是 `ui.py`，运行链路是：

```text
PyQt5 界面
  -> OpenCV 读取视频
  -> YOLO 权重检测行人
  -> DeepSORT 跟踪行人 ID
  -> 绘制历史轨迹和预测点
```

## 1. 推荐环境

```text
Python: 3.9 或 3.10
系统: macOS / Windows / Linux 均可
```

如果使用 Anaconda，建议新建独立环境：

```bash
conda create -n track python=3.9 -y
conda activate track
```

如果使用系统 Python，建议新建虚拟环境：

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

## 2. 安装 pip 依赖

进入项目文件夹：

```bash
cd "毕业设计"
python -m pip install --upgrade pip setuptools wheel
python -m pip install -r requirements_full.txt
```

如果只想用原来的依赖文件：

```bash
python -m pip install -r requirements.txt
```

## 3. PyTorch 安装提示

普通 CPU / macOS 环境通常可以直接：

```bash
python -m pip install torch torchvision
```

如果另一台电脑有 NVIDIA 显卡，建议到 PyTorch 官网选择对应 CUDA 版本生成安装命令：

```text
https://pytorch.org/get-started/locally/
```

不要混装 conda 的 `pytorch/libtorch` 和 pip 的 `torch`。如果出现 `torch` 导入失败，先卸载再按同一种方式重装。

## 4. 包名对照

```text
PyQt5              -> import PyQt5
opencv-python      -> import cv2
numpy              -> import numpy
torch              -> import torch
torchvision        -> import torchvision
PyYAML             -> import yaml
easydict           -> import easydict
scipy              -> import scipy
pandas             -> import pandas
requests           -> import requests
tqdm               -> import tqdm
Pillow             -> import PIL
matplotlib         -> import matplotlib
seaborn            -> import seaborn
thop               -> import thop
typing-extensions  -> import typing_extensions
certifi            -> import certifi
```

`models/`、`utils/`、`deep_sort/` 是项目自带代码，不需要 pip 安装。

## 5. 运行前检查

在项目目录执行：

```bash
python - <<'PY'
modules = [
    "PyQt5", "cv2", "numpy", "torch", "torchvision", "yaml", "easydict",
    "scipy", "pandas", "requests", "tqdm", "PIL", "matplotlib", "seaborn"
]
for name in modules:
    __import__(name)
print("第三方包导入检查通过")
PY
```

## 6. 启动项目

命令行运行：

```bash
python ui.py
```

macOS 可以双击：

```text
启动_mac.command
```

默认账号：

```text
账号: abc
密码: 123
```

## 7. 迁移时必须保留的模型文件

```text
weights/output_of_small_target_detection.pt
deep_sort/deep_sort/deep/checkpoint/ckpt.t7
```

这两个是大文件，但必须带走。缺少它们会导致检测或跟踪模型加载失败。
