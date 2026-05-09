#!/usr/bin/env python3
"""
Fine-tune a YOLOv5 pedestrian detector from pretrained weights.

This script keeps the training code outside the graduation project runtime:
it uses the official YOLOv5 repository for training, then copies best.pt back
to this project's weights directory.

Dataset layout expected by YOLOv5:

dataset/
  images/
    train/
    val/
  labels/
    train/
    val/

Each label txt line:
  0 x_center y_center width height

All coordinates must be normalized to 0..1. Class 0 is "person".
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

import yaml


PROJECT_DIR = Path(__file__).resolve().parent
DEFAULT_YOLOV5_DIR = PROJECT_DIR / "external" / "yolov5"
DEFAULT_DATA_YAML = PROJECT_DIR / "data" / "pedestrian.yaml"
DEFAULT_OUTPUT_WEIGHT = PROJECT_DIR / "weights" / "yolov5m_pedestrian_small.pt"


def run_command(cmd: list[str], cwd: Path | None = None) -> None:
    print("\n[run]", " ".join(cmd))
    subprocess.run(cmd, cwd=str(cwd) if cwd else None, check=True)


def clone_yolov5(yolov5_dir: Path) -> None:
    if yolov5_dir.exists():
        return

    yolov5_dir.parent.mkdir(parents=True, exist_ok=True)
    run_command(
        [
            "git",
            "clone",
            "--depth",
            "1",
            "https://github.com/ultralytics/yolov5.git",
            str(yolov5_dir),
        ]
    )


def install_yolov5_requirements(yolov5_dir: Path) -> None:
    requirements = yolov5_dir / "requirements.txt"
    if not requirements.exists():
        raise FileNotFoundError(f"Missing YOLOv5 requirements: {requirements}")

    run_command(
        [
            sys.executable,
            "-m",
            "pip",
            "install",
            "-r",
            str(requirements),
        ]
    )


def make_default_data_yaml(data_yaml: Path, dataset_dir: Path) -> None:
    data_yaml.parent.mkdir(parents=True, exist_ok=True)
    data = {
        "path": str(dataset_dir.resolve()),
        "train": "images/train",
        "val": "images/val",
        "names": {0: "person"},
    }
    data_yaml.write_text(yaml.safe_dump(data, allow_unicode=True, sort_keys=False), encoding="utf-8")
    print(f"[ok] Wrote dataset config: {data_yaml}")


def load_yaml(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as f:
        data = yaml.safe_load(f)
    if not isinstance(data, dict):
        raise ValueError(f"Dataset YAML must be a mapping: {path}")
    return data


def resolve_split_path(data_yaml: Path, data: dict[str, Any], key: str) -> Path:
    root = data.get("path")
    split = data.get(key)
    if not split:
        raise ValueError(f"Dataset YAML missing '{key}': {data_yaml}")

    split_path = Path(str(split))
    if split_path.is_absolute():
        return split_path

    if root:
        return Path(str(root)).expanduser().resolve() / split_path

    return data_yaml.parent.resolve() / split_path


def validate_yolo_dataset(data_yaml: Path) -> None:
    if not data_yaml.exists():
        raise FileNotFoundError(f"Dataset YAML not found: {data_yaml}")

    data = load_yaml(data_yaml)
    names = data.get("names")
    if names is None:
        raise ValueError("Dataset YAML must contain names: {0: person}")

    train_images = resolve_split_path(data_yaml, data, "train")
    val_images = resolve_split_path(data_yaml, data, "val")
    train_labels = Path(str(train_images).replace("/images/", "/labels/"))
    val_labels = Path(str(val_images).replace("/images/", "/labels/"))

    for folder in [train_images, val_images, train_labels, val_labels]:
        if not folder.exists():
            raise FileNotFoundError(f"Missing dataset folder: {folder}")

    image_suffixes = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}
    train_count = sum(1 for p in train_images.rglob("*") if p.suffix.lower() in image_suffixes)
    val_count = sum(1 for p in val_images.rglob("*") if p.suffix.lower() in image_suffixes)
    if train_count == 0:
        raise ValueError(f"No training images found in {train_images}")
    if val_count == 0:
        raise ValueError(f"No validation images found in {val_images}")

    print(f"[ok] Dataset looks ready: {train_count} train images, {val_count} val images")


def find_latest_best_weight(yolov5_dir: Path, run_name: str) -> Path:
    exact = yolov5_dir / "runs" / "train" / run_name / "weights" / "best.pt"
    if exact.exists():
        return exact

    candidates = sorted(
        (yolov5_dir / "runs" / "train").glob(f"{run_name}*/weights/best.pt"),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
    if not candidates:
        raise FileNotFoundError("Training finished, but best.pt was not found.")
    return candidates[0]


def train(args: argparse.Namespace) -> Path:
    yolov5_dir = args.yolov5_dir.resolve()
    data_yaml = args.data.resolve()
    output_weight = args.output.resolve()

    if args.make_data_yaml:
        if not args.dataset_dir:
            raise ValueError("--make-data-yaml requires --dataset-dir")
        make_default_data_yaml(data_yaml, args.dataset_dir.resolve())

    if args.auto_clone:
        clone_yolov5(yolov5_dir)

    train_py = yolov5_dir / "train.py"
    if not train_py.exists():
        raise FileNotFoundError(
            f"YOLOv5 train.py not found: {train_py}\n"
            "Use --auto-clone, or pass --yolov5-dir to an existing YOLOv5 repository."
        )

    if args.install_requirements:
        install_yolov5_requirements(yolov5_dir)

    validate_yolo_dataset(data_yaml)

    cmd = [
        sys.executable,
        str(train_py),
        "--img",
        str(args.imgsz),
        "--batch",
        str(args.batch),
        "--epochs",
        str(args.epochs),
        "--data",
        str(data_yaml),
        "--weights",
        args.weights,
        "--name",
        args.name,
        "--project",
        str(yolov5_dir / "runs" / "train"),
    ]

    if args.device:
        cmd += ["--device", args.device]
    if args.patience is not None:
        cmd += ["--patience", str(args.patience)]
    if args.cache:
        cmd += ["--cache"]
    if args.workers is not None:
        cmd += ["--workers", str(args.workers)]

    run_command(cmd, cwd=yolov5_dir)

    best_weight = find_latest_best_weight(yolov5_dir, args.name)
    output_weight.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(best_weight, output_weight)

    print(f"\n[ok] Fine-tuned weight copied to: {output_weight}")
    return output_weight


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Fine-tune YOLOv5 for pedestrian small-object detection."
    )
    parser.add_argument("--data", type=Path, default=DEFAULT_DATA_YAML, help="Path to YOLOv5 data yaml.")
    parser.add_argument("--dataset-dir", type=Path, help="Dataset root used when creating a default data yaml.")
    parser.add_argument("--make-data-yaml", action="store_true", help="Create a person-only data yaml before training.")
    parser.add_argument("--yolov5-dir", type=Path, default=DEFAULT_YOLOV5_DIR, help="YOLOv5 repository path.")
    parser.add_argument("--auto-clone", action="store_true", help="Clone official YOLOv5 if --yolov5-dir does not exist.")
    parser.add_argument("--install-requirements", action="store_true", help="Install YOLOv5 training requirements.")
    parser.add_argument("--weights", default="yolov5m.pt", help="Pretrained YOLOv5 weight, such as yolov5s.pt or yolov5m.pt.")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT_WEIGHT, help="Where to copy the fine-tuned best.pt.")
    parser.add_argument("--name", default="pedestrian_small_yolov5m", help="YOLOv5 training run name.")
    parser.add_argument("--imgsz", type=int, default=1280, help="Training image size. Use 960 or 1280 for small pedestrians.")
    parser.add_argument("--batch", type=int, default=8, help="Batch size. Lower it if GPU memory is not enough.")
    parser.add_argument("--epochs", type=int, default=100, help="Number of training epochs.")
    parser.add_argument("--device", default="", help="CUDA device such as 0, or cpu. Empty means YOLOv5 auto-selects.")
    parser.add_argument("--patience", type=int, default=30, help="Early stopping patience.")
    parser.add_argument("--workers", type=int, default=4, help="Dataloader workers.")
    parser.add_argument("--cache", action="store_true", help="Cache images for faster training.")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    trained_weight = train(args)
    print("\nNext step:")
    print("  Update detector_CPU.py so self.weights points to:")
    print(f"  {trained_weight}")
    print("  If you train with --imgsz 1280, also set self.img_size = 1280 for inference.")


if __name__ == "__main__":
    main()
