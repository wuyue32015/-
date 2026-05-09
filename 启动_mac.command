#!/bin/zsh
cd "$(dirname "$0")" || exit 1
export MPLCONFIGDIR="$(pwd)/.matplotlib-cache"
mkdir -p "$MPLCONFIGDIR"

if [ -d ".venv" ]; then
  source ".venv/bin/activate"
  PYTHON_BIN="python"
else
  PYTHON_BIN="python3"
fi

"$PYTHON_BIN" - <<'PY'
import sys

missing = []
for name in ["PyQt5", "cv2", "numpy", "yaml", "easydict", "scipy", "pandas", "requests", "tqdm", "PIL"]:
    try:
        __import__(name)
    except Exception:
        missing.append(name)

if missing:
    print("缺少运行依赖：", ", ".join(missing))
    print("请先运行当前文件夹里的：安装依赖_mac.command")
    sys.exit(1)

try:
    import torch
except Exception as exc:
    print("PyTorch 导入失败，通常是 torch/libtorch 版本混装导致。")
    print("请先运行当前文件夹里的：修复_pytorch.command")
    print("原始错误：", exc)
    sys.exit(1)
PY

"$PYTHON_BIN" ui.py
