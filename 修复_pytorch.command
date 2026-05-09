#!/bin/zsh
set -e

CONDA_BIN="/opt/anaconda3/bin/conda"
ENV_NAME="track"
PY_BIN="/opt/anaconda3/envs/${ENV_NAME}/bin/python"

cd "$(dirname "$0")" || exit 1

echo "正在修复 ${ENV_NAME} 环境里的 PyTorch 版本冲突..."

if [ ! -x "$CONDA_BIN" ]; then
  echo "没有找到 Anaconda：$CONDA_BIN"
  exit 1
fi

if [ ! -x "$PY_BIN" ]; then
  echo "没有找到 Python 环境：$PY_BIN"
  exit 1
fi

"$PY_BIN" -m pip uninstall -y torch || true

"$CONDA_BIN" install -n "$ENV_NAME" --offline --force-reinstall -y \
  pytorch=2.10.0 \
  libtorch=2.10.0 \
  torchvision=0.25.0

"$PY_BIN" - <<'PY'
import torch
import torchvision

print("PyTorch 修复完成")
print("torch:", torch.__version__)
print("torchvision:", torchvision.__version__)
PY

echo "现在可以重新运行 启动_mac.command"
