import torch
from pathlib import Path

from deep_sort.utils.parser import get_config
from deep_sort.deep_sort import DeepSort


BASE_DIR = Path(__file__).resolve().parent
deepsort = None


def _build_deepsort():
    cfg = get_config()
    cfg.merge_from_file(str(BASE_DIR / "deep_sort" / "configs" / "deep_sort.yaml"))

    reid_ckpt = Path(cfg.DEEPSORT.REID_CKPT)
    if not reid_ckpt.is_absolute():
        reid_ckpt = BASE_DIR / reid_ckpt

    return DeepSort(
        str(reid_ckpt),
        max_dist=cfg.DEEPSORT.MAX_DIST,
        min_confidence=cfg.DEEPSORT.MIN_CONFIDENCE,
        nms_max_overlap=cfg.DEEPSORT.NMS_MAX_OVERLAP,
        max_iou_distance=cfg.DEEPSORT.MAX_IOU_DISTANCE,
        max_age=cfg.DEEPSORT.MAX_AGE,
        n_init=cfg.DEEPSORT.N_INIT,
        nn_budget=cfg.DEEPSORT.NN_BUDGET,
        use_cuda=torch.cuda.is_available(),
    )


def reset_tracker():
    global deepsort
    deepsort = _build_deepsort()


def update(bboxes, image):
    global deepsort
    if deepsort is None:
        reset_tracker()

    bbox_xywh = []
    confs = []
    bboxes2draw = []

    if not bboxes:
        return bboxes2draw

    for x1, y1, x2, y2, _label, conf in bboxes:
        bbox_xywh.append([
            int((x1 + x2) * 0.5),
            int((y1 + y2) * 0.5),
            x2 - x1,
            y2 - y1,
        ])
        confs.append(conf)

    outputs = deepsort.update(torch.Tensor(bbox_xywh), torch.Tensor(confs), image)
    for x1, y1, x2, y2, track_id in list(outputs):
        center_x = (x1 + x2) * 0.5
        center_y = (y1 + y2) * 0.5
        label = search_label(
            center_x=center_x,
            center_y=center_y,
            bboxes_xyxy=bboxes,
            max_dist_threshold=20.0,
        )
        bboxes2draw.append((x1, y1, x2, y2, label, track_id))

    return bboxes2draw


def search_label(center_x, center_y, bboxes_xyxy, max_dist_threshold):
    """在 YOLO 检测框中找到与 DeepSORT 跟踪框中心点最接近的类别。"""
    best_label = ""
    best_dist = None

    for x1, y1, x2, y2, label, _conf in bboxes_xyxy:
        bbox_center_x = (x1 + x2) * 0.5
        bbox_center_y = (y1 + y2) * 0.5
        dist_x = abs(bbox_center_x - center_x)
        dist_y = abs(bbox_center_y - center_y)

        if dist_x >= max_dist_threshold or dist_y >= max_dist_threshold:
            continue

        avg_dist = (dist_x + dist_y) * 0.5
        if best_dist is None or avg_dist < best_dist:
            best_dist = avg_dist
            best_label = label

    return best_label
