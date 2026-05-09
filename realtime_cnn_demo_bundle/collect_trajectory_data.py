import argparse
import csv
import time
from pathlib import Path

import cv2

from realtime_pedestrian_cnn_demo import (
    HSVIdentityLocker,
    MobileNetSSDPedestrianDetector,
    draw_status,
    foot_point_from_bbox,
)


BASE_DIR = Path(__file__).resolve().parent


def parse_args():
    parser = argparse.ArgumentParser(description="采集训练用行人脚底轨迹 CSV")
    parser.add_argument("--camera", type=int, default=0, help="摄像头编号，默认 0")
    parser.add_argument(
        "--output",
        default=str(BASE_DIR / "trajectory_data.csv"),
        help="输出 CSV 文件路径",
    )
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
    parser.add_argument("--confidence", type=float, default=0.45, help="检测置信度阈值")
    parser.add_argument("--score-threshold", type=float, default=0.5, help="身份匹配阈值")
    return parser.parse_args()


def main():
    args = parse_args()
    output_path = Path(args.output)

    detector = MobileNetSSDPedestrianDetector(
        args.prototxt,
        args.caffemodel,
        confidence_threshold=args.confidence,
    )
    identity_locker = HSVIdentityLocker(score_threshold=args.score_threshold)

    cap = cv2.VideoCapture(args.camera)
    if not cap.isOpened():
        raise RuntimeError(f"无法打开摄像头: {args.camera}")

    frame_index = 0
    fps = 0.0
    last_time = time.perf_counter()
    window_name = "Collect Trajectory Data"

    with output_path.open("w", newline="", encoding="utf-8") as file_obj:
        writer = csv.writer(file_obj)
        writer.writerow(
            [
                "track_id",
                "frame",
                "time",
                "x",
                "y",
                "left",
                "top",
                "right",
                "bottom",
                "score",
                "matched",
            ]
        )

        try:
            while True:
                ok, frame = cap.read()
                if not ok or frame is None:
                    print("[读取失败] 无法从摄像头读取画面")
                    break

                frame_index += 1
                pedestrians = detector.detect(frame)
                locked_bbox, matched = identity_locker.select(frame, pedestrians)

                if locked_bbox is not None:
                    left, top, right, bottom = locked_bbox
                    x, y = foot_point_from_bbox(locked_bbox)
                    box_color = (0, 255, 0) if matched else (0, 200, 255)
                    cv2.rectangle(frame, (left, top), (right, bottom), box_color, 2)
                    cv2.circle(frame, (int(round(x)), int(round(y))), 5, (255, 0, 0), -1)

                    if matched:
                        writer.writerow(
                            [
                                0,
                                frame_index,
                                f"{time.time():.6f}",
                                f"{x:.3f}",
                                f"{y:.3f}",
                                left,
                                top,
                                right,
                                bottom,
                                "" if identity_locker.last_score is None else f"{identity_locker.last_score:.6f}",
                                int(matched),
                            ]
                        )

                now = time.perf_counter()
                dt = max(now - last_time, 1e-6)
                instant_fps = 1.0 / dt
                fps = instant_fps if fps == 0.0 else 0.9 * fps + 0.1 * instant_fps
                last_time = now

                draw_status(frame, fps, identity_locker.last_score, matched)
                cv2.putText(
                    frame,
                    f"saving: {output_path.name}",
                    (12, 88),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.65,
                    (0, 255, 255),
                    2,
                    cv2.LINE_AA,
                )
                cv2.imshow(window_name, frame)

                key = cv2.waitKey(1) & 0xFF
                if key == ord("q"):
                    break
                if key == ord("r"):
                    identity_locker.reset()
                    print("[重新锁定] 已清空模板，将在下一帧重新选择中央行人")
        finally:
            cap.release()
            cv2.destroyAllWindows()

    print(f"[完成] 轨迹数据已保存到: {output_path}")


if __name__ == "__main__":
    main()
