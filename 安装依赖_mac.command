#!/bin/zsh
set -e

cd "$(dirname "$0")" || exit 1

if [ -d ".venv" ]; then
  source ".venv/bin/activate"
  PYTHON_BIN="python"
else
  PYTHON_BIN="python3"
fi

echo "正在安装运行所需依赖..."
echo "注意：这个脚本不会安装或升级 PyTorch，避免再次造成 torch/libtorch 版本冲突。"

"$PYTHON_BIN" -m pip install \
  "scipy>=1.10.0" \
  "pandas>=2.0.0" \
  "requests>=2.31.0" \
  "tqdm>=4.66.0" \
  "seaborn>=0.13.0" \
  "certifi" \
  "Pillow>=9.0.0"

"$PYTHON_BIN" - <<'PY'
modules = ["scipy", "pandas", "requests", "tqdm", "seaborn", "PIL"]
for name in modules:
    __import__(name)
print("依赖安装完成")
PY

echo "现在可以重新运行 启动_mac.command"
