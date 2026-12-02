
from pathlib import Path
import pandas as pd

PROJECT = Path(r"E:\Sejal\panvel-tree-system")
CSV = PROJECT / "results" / "unseen_epoch3" / "epoch3_unseen_predictions.csv"

df = pd.read_csv(CSV)

def iou(a, b):
    x1 = max(a[0], b[0])
    y1 = max(a[1], b[1])
    x2 = min(a[2], b[2])
    y2 = min(a[3], b[3])

    inter = max(0, x2-x1) * max(0, y2-y1)
    area_a = max(0, a[2]-a[0]) * max(0, a[3]-a[1])
    area_b = max(0, b[2]-b[0]) * max(0, b[3]-b[1])
    union = area_a + area_b - inter

    return inter / union if union > 0 else 0

def nms_count(group, threshold):
    group = group.sort_values("score", ascending=False)
    boxes = group[["xmin", "ymin", "xmax", "ymax"]].values.tolist()
    scores = group["score"].tolist()

    kept = 0

    while boxes:
        best = max(range(len(scores)), key=lambda i: scores[i])
        best_box = boxes[best]
        kept += 1

        remaining = [
            i for i in range(len(boxes))
            if i != best and iou(best_box, boxes[i]) <= threshold
        ]

        boxes = [boxes[i] for i in remaining]
        scores = [scores[i] for i in remaining]

    return kept

print("\n========== NMS THRESHOLD COMPARISON ==========")

for threshold in [0.5, 0.4, 0.3, 0.2]:
    total = sum(
        nms_count(group, threshold)
        for _, group in df.groupby("image_name")
    )

    print(
        f"IoU {threshold:.1f}: "
        f"{total} boxes kept, "
        f"{len(df)-total} removed"
    )
