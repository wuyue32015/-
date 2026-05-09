import argparse
import math
import time
from collections import deque
from pathlib import Path

import cv2
import numpy as np
import torch


BASE_DIR = Path(__file__).resolve().parent
PERSON_CLASS_ID = 15
HISTORY_LEN = 8
PREDICT_STEPS = 12


class MobileNetSSDPedestrianDetector:
    """使用 OpenCV DNN + MobileNet-SSD 检测画面中的行人。"""

    def __init__(self, prototxt_path, caffemodel_path, confidence_threshold=0.45):
        self.prototxt_path = Path(prototxt_path)
        self.caffemodel_path = Path(caffemodel_path)
        self.confidence_threshold = confidence_threshold

        if not self.prototxt_path.exists():
            raise FileNotFoundError(f"找不到模型结构文件: {self.prototxt_path}")
        if not self.caffemodel_path.exists():
            raise FileNotFoundError(f"找不到模型权重文件: {self.caffemodel_path}")

        self.net = cv2.dnn.readNetFromCaffe(
            str(self.prototxt_path),
            str(self.caffemodel_path),
        )

    def detect(self, frame):
        height, width = frame.shape[:2]
        blob = cv2.dnn.blobFromImage(
            frame,
            scalefactor=0.007843,
            size=(300, 300),
            mean=127.5,
        )
        self.net.setInput(blob)
        outputs = self.net.forward()

        pedestrians = []
        for i in range(outputs.shape[2]):
            confidence = float(outputs[0, 0, i, 2])
            class_id = int(outputs[0, 0, i, 1])
            if class_id != PERSON_CLASS_ID or confidence < self.confidence_threshold:
                continue

            box = outputs[0, 0, i, 3:7] * np.array([width, height, width, height])
            left, top, right, bottom = box.astype(int)
            left = max(0, min(left, width - 1))
            top = max(0, min(top, height - 1))
            right = max(0, min(right, width - 1))
            bottom = max(0, min(bottom, height - 1))

            if right <= left or bottom <= top:
                continue

            area = float((right - left) * (bottom - top))
            center = ((left + right) * 0.5, (top + bottom) * 0.5)
            foot = ((left + right) * 0.5, float(bottom))
            pedestrians.append(
                {
                    "bbox": (left, top, right, bottom),
                    "confidence": confidence,
                    "area": area,
                    "center": center,
                    "foot": foot,
                }
            )

        return pedestrians


class HSVIdentityLocker:
    """按面积、中心位置和 HSV 颜色直方图相似度锁定主要行人。"""

    def __init__(self, score_threshold=0.5):
        self.score_threshold = score_threshold
        self.template_hist = None
        self.locked_bbox = None
        self.last_score = None

    def reset(self):
        self.template_hist = None
        self.locked_bbox = None
        self.last_score = None

    def select(self, frame, pedestrians):
        if not pedestrians:
            self.last_score = None
            return self.locked_bbox, False

        if self.template_hist is None:
            target = self._select_initial_target(frame, pedestrians)
            self.template_hist = self._calc_hs_hist(frame, target["bbox"])
            self.locked_bbox = target["bbox"]
            self.last_score = 1.0
            return self.locked_bbox, True

        best_target, best_score = self._score_candidates(frame, pedestrians)
        self.last_score = best_score

        if best_target is not None and best_score >= self.score_threshold:
            self.locked_bbox = best_target["bbox"]
            return self.locked_bbox, True

        # 当前帧没有可信匹配时，维持上一帧身份，不把错误检测写入历史轨迹。
        return self.locked_bbox, False

    def _select_initial_target(self, frame, pedestrians):
        height, width = frame.shape[:2]
        x1, x2 = width * 0.25, width * 0.75
        y1, y2 = height * 0.20, height * 0.90

        central_pedestrians = [
            person
            for person in pedestrians
            if x1 <= person["center"][0] <= x2 and y1 <= person["center"][1] <= y2
        ]
        candidates = central_pedestrians if central_pedestrians else pedestrians
        return max(candidates, key=lambda person: person["area"])

    def _score_candidates(self, frame, pedestrians):
        max_area = max(person["area"] for person in pedestrians) or 1.0

        best_target = None
        best_score = -1.0
        for person in pedestrians:
            area_score = np.clip(person["area"] / max_area, 0.0, 1.0)
            center_score = self._center_gaussian_score(frame, person["center"])
            hist_score = self._hist_similarity(frame, person["bbox"])

            score = 0.4 * area_score + 0.3 * center_score + 0.3 * hist_score
            if score > best_score:
                best_target = person
                best_score = score

        return best_target, float(best_score)

    @staticmethod
    def _center_gaussian_score(frame, center):
        height, width = frame.shape[:2]
        frame_center = np.array([width * 0.5, height * 0.5], dtype=np.float32)
        point = np.array(center, dtype=np.float32)
        sigma = max(width, height) * 0.30
        dist2 = float(np.sum((point - frame_center) ** 2))
        return math.exp(-dist2 / (2.0 * sigma * sigma))

    def _hist_similarity(self, frame, bbox):
        hist = self._calc_hs_hist(frame, bbox)
        if hist is None or self.template_hist is None:
            return 0.0

        distance = cv2.compareHist(self.template_hist, hist, cv2.HISTCMP_BHATTACHARYYA)
        return float(np.clip(1.0 - distance, 0.0, 1.0))

    @staticmethod
    def _calc_hs_hist(frame, bbox):
        left, top, right, bottom = bbox
        roi = frame[top:bottom, left:right]
        if roi.size == 0:
            return None

        hsv = cv2.cvtColor(roi, cv2.COLOR_BGR2HSV)
        hist = cv2.calcHist(
            [hsv],
            channels=[0, 1],
            mask=None,
            histSize=[50, 60],
            ranges=[0, 180, 0, 256],
        )
        hist = cv2.normalize(hist, hist, norm_type=cv2.NORM_L1)
        return hist.astype(np.float32)


class TrajectoryPredictor:
    """加载改进 1D CNN，并把 8 个历史脚底点编码为模型输入。"""

    def __init__(self, checkpoint_path, device=None):
        self.checkpoint_path = Path(checkpoint_path)
        if not self.checkpoint_path.exists():
            raise FileNotFoundError(f"找不到 CNN 权重文件: {self.checkpoint_path}")

        try:
            from model import ImprovedTrajectoryCNN
        except ImportError as exc:
            raise ImportError("找不到 model.py 或 ImprovedTrajectoryCNN 类定义") from exc

        self.device = torch.device(
            device if device else ("cuda" if torch.cuda.is_available() else "cpu")
        )
        self.model = ImprovedTrajectoryCNN().to(self.device)
        self._load_checkpoint()
        self.model.eval()

    def _load_checkpoint(self):
        checkpoint = torch.load(self.checkpoint_path, map_location=self.device)
        if isinstance(checkpoint, dict):
            state_dict = (
                checkpoint.get("model_state_dict")
                or checkpoint.get("state_dict")
                or checkpoint
            )
        else:
            state_dict = checkpoint

        clean_state_dict = {}
        for key, value in state_dict.items():
            clean_key = key.replace("module.", "", 1)
            clean_state_dict[clean_key] = value

        self.model.load_state_dict(clean_state_dict, strict=False)

    def predict(self, history_points):
        if len(history_points) < HISTORY_LEN:
            return None

        coords = np.asarray(history_points, dtype=np.float32)
        displacements = coords[1:] - coords[:-1]
        dx = displacements[:, 0]
        dy = displacements[:, 1]
        step_len = np.sqrt(dx * dx + dy * dy)
        theta = np.arctan2(dy, dx)

        # 7x4 编码：[dx, dy, 位移模长, 方向角]，再转为 1D CNN 需要的 (1, 4, 7)。
        features = np.stack([dx, dy, step_len, theta], axis=1)
        tensor = torch.from_numpy(features.T).unsqueeze(0).float().to(self.device)

        with torch.no_grad():
            output = self.model(tensor)
            if isinstance(output, (tuple, list)):
                output = output[0]
            relative = output.reshape(1, PREDICT_STEPS, 2)[0].detach().cpu().numpy()

        last_point = coords[-1]
        absolute = last_point + np.cumsum(relative, axis=0)
        return absolute


def foot_point_from_bbox(bbox):
    left, _top, right, bottom = bbox
    return (float((left + right) * 0.5), float(bottom))


def draw_arrow_path(frame, points, color, thickness=2):
    if points is None or len(points) < 2:
        return

    int_points = [(int(round(x)), int(round(y))) for x, y in points]
    for start, end in zip(int_points[:-1], int_points[1:]):
        cv2.arrowedLine(frame, start, end, color, thickness, tipLength=0.25)


def draw_prediction_points(frame, points):
    if points is None or len(points) == 0:
        return

    for x, y in points[:-1]:
        cv2.circle(frame, (int(round(x)), int(round(y))), 3, (0, 0, 255), -1)

    end_x, end_y = points[-1]
    cv2.circle(frame, (int(round(end_x)), int(round(end_y))), 7, (0, 0, 255), -1)


def draw_status(frame, fps, score, locked):
    status = "LOCKED" if locked else "HOLD"
    score_text = "N/A" if score is None else f"{score:.2f}"
    cv2.putText(
        frame,
        f"FPS: {fps:.1f}  ID: {status}  score: {score_text}",
        (12, 28),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.75,
        (0, 255, 255),
        2,
        cv2.LINE_AA,
    )
    cv2.putText(
        frame,
        "q: quit   r: relock",
        (12, 58),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.65,
        (0, 255, 255),
        2,
        cv2.LINE_AA,
    )


def parse_args():
    parser = argparse.ArgumentParser(description="实时行人轨迹预测演示程序")
    parser.add_argument("--camera", type=int, default=0, help="摄像头编号，默认 0")
    parser.add_argument(
        "--prototxt",
        default=str(BASE_DIR / "MobileNetSSD_deploy.prototxt"),
        help="MobileNet-SSD prototxt 文件路径",
    )
    parser.add_argument(
        "--caffemodel",
        default=str(BASE_DIR / "MobileNetSSD_deploy.caffemodel"),
        help="MobileNet-SSD caffemodel 文件路径",
    )
    parser.add_argument(
        "--checkpoint",
        default=str(BASE_DIR / "improved_cnn.pth"),
        help="改进 1D CNN 权重文件路径",
    )
    parser.add_argument("--confidence", type=float, default=0.45, help="检测置信度阈值")
    parser.add_argument("--score-threshold", type=float, default=0.5, help="身份匹配阈值")
    return parser.parse_args()


def main():
    args = parse_args()

    try:
        detector = MobileNetSSDPedestrianDetector(
            args.prototxt,
            args.caffemodel,
            confidence_threshold=args.confidence,
        )
        identity_locker = HSVIdentityLocker(score_threshold=args.score_threshold)
        trajectory_predictor = TrajectoryPredictor(args.checkpoint)
    except Exception as exc:
        print(f"[初始化失败] {exc}")
        return

    cap = cv2.VideoCapture(args.camera)
    if not cap.isOpened():
        print(f"[摄像头错误] 无法打开摄像头: {args.camera}")
        return

    history_points = deque(maxlen=HISTORY_LEN)
    fps = 0.0
    last_time = time.perf_counter()
    window_name = "Real-time Pedestrian Trajectory Prediction"

    try:
        while True:
            ok, frame = cap.read()
            if not ok or frame is None:
                print("[读取失败] 无法从摄像头读取画面")
                break

            pedestrians = detector.detect(frame)
            locked_bbox, matched = identity_locker.select(frame, pedestrians)

            if locked_bbox is not None:
                left, top, right, bottom = locked_bbox
                box_color = (0, 255, 0) if matched else (0, 200, 255)
                cv2.rectangle(frame, (left, top), (right, bottom), box_color, 2)

                if matched:
                    history_points.append(foot_point_from_bbox(locked_bbox))

            predicted_points = None
            if len(history_points) == HISTORY_LEN:
                try:
                    predicted_points = trajectory_predictor.predict(history_points)
                except Exception as exc:
                    cv2.putText(
                        frame,
                        f"Prediction error: {exc}",
                        (12, frame.shape[0] - 18),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.55,
                        (0, 0, 255),
                        2,
                        cv2.LINE_AA,
                    )

            draw_arrow_path(frame, list(history_points), (255, 0, 0), thickness=2)
            draw_arrow_path(frame, predicted_points, (0, 0, 255), thickness=2)
            draw_prediction_points(frame, predicted_points)

            now = time.perf_counter()
            dt = max(now - last_time, 1e-6)
            instant_fps = 1.0 / dt
            fps = instant_fps if fps == 0.0 else 0.9 * fps + 0.1 * instant_fps
            last_time = now

            draw_status(frame, fps, identity_locker.last_score, matched)
            cv2.imshow(window_name, frame)

            key = cv2.waitKey(1) & 0xFF
            if key == ord("q"):
                break
            if key == ord("r"):
                identity_locker.reset()
                history_points.clear()
                print("[重新锁定] 已清空模板和轨迹历史，将在下一帧重新选择中央行人")

    except KeyboardInterrupt:
        print("\n[退出] 收到 Ctrl+C")
    finally:
        cap.release()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
