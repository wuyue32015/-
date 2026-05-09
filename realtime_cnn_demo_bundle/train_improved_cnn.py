import argparse
import csv
import math
import random
from collections import defaultdict
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
from torch.utils.data import DataLoader, Dataset, random_split

from model import ImprovedTrajectoryCNN


BASE_DIR = Path(__file__).resolve().parent
HISTORY_LEN = 8
PREDICT_STEPS = 12
TOTAL_WINDOW = HISTORY_LEN + PREDICT_STEPS


class TrajectoryDataset(Dataset):
    def __init__(self, csv_paths, stride=1):
        self.samples = []
        for csv_path in csv_paths:
            tracks = load_tracks(csv_path)
            self.samples.extend(build_samples(tracks, stride=stride))

        if not self.samples:
            raise ValueError("没有生成任何训练样本，请确认 CSV 至少包含连续 20 个点")

    def __len__(self):
        return len(self.samples)

    def __getitem__(self, index):
        features, targets = self.samples[index]
        return torch.from_numpy(features), torch.from_numpy(targets)


def load_tracks(csv_path):
    csv_path = Path(csv_path)
    if not csv_path.exists():
        raise FileNotFoundError(f"找不到轨迹 CSV: {csv_path}")

    tracks = defaultdict(list)
    with csv_path.open("r", newline="", encoding="utf-8") as file_obj:
        sample = file_obj.read(4096)
        file_obj.seek(0)
        has_header = csv.Sniffer().has_header(sample) if sample.strip() else False

        if has_header:
            reader = csv.DictReader(file_obj)
            for row_index, row in enumerate(reader):
                track_id = row.get("track_id") or row.get("id") or "0"
                frame = row.get("frame") or row.get("frame_id") or row_index
                x = row.get("x") or row.get("foot_x") or row.get("center_x")
                y = row.get("y") or row.get("foot_y") or row.get("center_y")
                if x is None or y is None:
                    continue
                tracks[str(track_id)].append((int(float(frame)), float(x), float(y)))
        else:
            reader = csv.reader(file_obj)
            for row_index, row in enumerate(reader):
                if len(row) < 2:
                    continue
                # 无表头时支持: x,y 或 frame,x,y 或 track_id,frame,x,y。
                if len(row) >= 4:
                    track_id, frame, x, y = row[0], row[1], row[2], row[3]
                elif len(row) == 3:
                    track_id, frame, x, y = "0", row[0], row[1], row[2]
                else:
                    track_id, frame, x, y = "0", row_index, row[0], row[1]
                tracks[str(track_id)].append((int(float(frame)), float(x), float(y)))

    sorted_tracks = {}
    for track_id, points in tracks.items():
        points = sorted(points, key=lambda item: item[0])
        sorted_tracks[track_id] = np.asarray([[x, y] for _frame, x, y in points], dtype=np.float32)
    return sorted_tracks


def build_samples(tracks, stride=1):
    samples = []
    for coords in tracks.values():
        if len(coords) < TOTAL_WINDOW:
            continue

        for start in range(0, len(coords) - TOTAL_WINDOW + 1, stride):
            window = coords[start : start + TOTAL_WINDOW]
            history = window[:HISTORY_LEN]
            future = window[HISTORY_LEN:]

            history_disp = history[1:] - history[:-1]
            dx = history_disp[:, 0]
            dy = history_disp[:, 1]
            step_len = np.sqrt(dx * dx + dy * dy)
            theta = np.arctan2(dy, dx)

            # 输入: (4, 7)，与实时演示脚本保持一致。
            features = np.stack([dx, dy, step_len, theta], axis=0).astype(np.float32)

            # 标签: 未来每一帧相对上一帧的位移，输出后可累加还原绝对坐标。
            previous = np.vstack([history[-1:], future[:-1]])
            targets = (future - previous).astype(np.float32)
            samples.append((features, targets))

    return samples


def set_seed(seed):
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)


def train_one_epoch(model, loader, criterion, optimizer, device):
    model.train()
    total_loss = 0.0
    for features, targets in loader:
        features = features.to(device).float()
        targets = targets.to(device).float()

        optimizer.zero_grad(set_to_none=True)
        predictions = model(features)
        loss = criterion(predictions, targets)
        loss.backward()
        optimizer.step()

        total_loss += loss.item() * features.size(0)

    return total_loss / len(loader.dataset)


def evaluate(model, loader, criterion, device):
    model.eval()
    total_loss = 0.0
    with torch.no_grad():
        for features, targets in loader:
            features = features.to(device).float()
            targets = targets.to(device).float()
            predictions = model(features)
            loss = criterion(predictions, targets)
            total_loss += loss.item() * features.size(0)

    return total_loss / len(loader.dataset)


def parse_args():
    parser = argparse.ArgumentParser(description="训练 improved_cnn.pth")
    parser.add_argument(
        "--csv",
        nargs="+",
        default=[str(BASE_DIR / "trajectory_data.csv")],
        help="轨迹 CSV 文件，可传多个",
    )
    parser.add_argument(
        "--output",
        default=str(BASE_DIR / "improved_cnn.pth"),
        help="输出权重路径",
    )
    parser.add_argument("--epochs", type=int, default=120, help="训练轮数")
    parser.add_argument("--batch-size", type=int, default=64, help="batch size")
    parser.add_argument("--lr", type=float, default=1e-3, help="学习率")
    parser.add_argument("--stride", type=int, default=1, help="滑窗步长")
    parser.add_argument("--val-ratio", type=float, default=0.2, help="验证集比例")
    parser.add_argument("--seed", type=int, default=42, help="随机种子")
    return parser.parse_args()


def main():
    args = parse_args()
    set_seed(args.seed)

    dataset = TrajectoryDataset(args.csv, stride=args.stride)
    val_size = max(1, int(len(dataset) * args.val_ratio))
    train_size = len(dataset) - val_size
    if train_size <= 0:
        raise ValueError("训练样本太少，请采集更长的轨迹数据")

    train_dataset, val_dataset = random_split(
        dataset,
        [train_size, val_size],
        generator=torch.Generator().manual_seed(args.seed),
    )

    train_loader = DataLoader(
        train_dataset,
        batch_size=args.batch_size,
        shuffle=True,
        drop_last=False,
    )
    val_loader = DataLoader(
        val_dataset,
        batch_size=args.batch_size,
        shuffle=False,
        drop_last=False,
    )

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model = ImprovedTrajectoryCNN().to(device)
    criterion = nn.MSELoss()
    optimizer = torch.optim.AdamW(model.parameters(), lr=args.lr, weight_decay=1e-4)

    best_val_loss = math.inf
    output_path = Path(args.output)

    print(f"[数据] samples={len(dataset)} train={train_size} val={val_size}")
    print(f"[设备] {device}")

    for epoch in range(1, args.epochs + 1):
        train_loss = train_one_epoch(model, train_loader, criterion, optimizer, device)
        val_loss = evaluate(model, val_loader, criterion, device)

        if val_loss < best_val_loss:
            best_val_loss = val_loss
            torch.save(
                {
                    "model_state_dict": model.state_dict(),
                    "history_len": HISTORY_LEN,
                    "predict_steps": PREDICT_STEPS,
                    "feature_order": ["dx", "dy", "step_len", "theta"],
                    "target": "future_step_displacement",
                    "best_val_loss": best_val_loss,
                },
                output_path,
            )

        print(
            f"epoch {epoch:03d}/{args.epochs} "
            f"train_loss={train_loss:.6f} val_loss={val_loss:.6f} "
            f"best={best_val_loss:.6f}"
        )

    print(f"[完成] 最佳权重已保存到: {output_path}")


if __name__ == "__main__":
    main()
