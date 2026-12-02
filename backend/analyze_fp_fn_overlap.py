
from pathlib import Path
import pandas as pd

PROJECT_DIR = Path(__file__).resolve().parent.parent

INPUT_DIR = PROJECT_DIR / "results" / "validation_error_analysis"
OUTPUT_DIR = INPUT_DIR

fp = pd.read_csv(INPUT_DIR / "false_positives.csv")
fn = pd.read_csv(INPUT_DIR / "false_negatives.csv")


def calculate_iou(a, b):
    x1 = max(a[0], b[0])
    y1 = max(a[1], b[1])
    x2 = min(a[2], b[2])
    y2 = min(a[3], b[3])

    intersection = max(0, x2 - x1) * max(0, y2 - y1)

    area_a = max(0, a[2] - a[0]) * max(0, a[3] - a[1])
    area_b = max(0, b[2] - b[0]) * max(0, b[3] - b[1])

    union = area_a + area_b - intersection

    return intersection / union if union > 0 else 0


results = []

for image_name in fp["image_path"].unique():

    image_fp = fp[fp["image_path"] == image_name]
    image_fn = fn[fn["image_path"] == image_name]

    for fp_index, pred in image_fp.iterrows():

        pred_box = [
            pred["pred_xmin"],
            pred["pred_ymin"],
            pred["pred_xmax"],
            pred["pred_ymax"]
        ]

        best_iou = 0
        best_fn = None

        for fn_index, actual in image_fn.iterrows():

            actual_box = [
                actual["gt_xmin"],
                actual["gt_ymin"],
                actual["gt_xmax"],
                actual["gt_ymax"]
            ]

            iou = calculate_iou(pred_box, actual_box)

            if iou > best_iou:
                best_iou = iou
                best_fn = fn_index

        results.append({
            "image_path": image_name,
            "fp_index": fp_index,
            "nearest_fn_index": best_fn,
            "best_iou": best_iou
        })


result_df = pd.DataFrame(results)

output_file = OUTPUT_DIR / "fp_fn_overlap_analysis.csv"
result_df.to_csv(output_file, index=False)

print("\n========== FP-FN OVERLAP ANALYSIS ==========")

print("Total false positives:", len(fp))
print("Total false negatives:", len(fn))

print("FP with IoU >= 0.30:", (result_df["best_iou"] >= 0.30).sum())
print("FP with IoU >= 0.20:", (result_df["best_iou"] >= 0.20).sum())
print("FP with IoU < 0.20:", (result_df["best_iou"] < 0.20).sum())

print("\nTop 15 closest FP-FN pairs:")

print(
    result_df.sort_values("best_iou", ascending=False)
    .head(15)
    .to_string(index=False)
)

print("\nSaved:", output_file)
