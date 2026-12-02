
from pathlib import Path
import pandas as pd

PROJECT_DIR = Path(__file__).resolve().parent.parent

INPUT_DIR = PROJECT_DIR / "results" / "validation_error_analysis"

PREDICTIONS_FILE = INPUT_DIR / "validation_predictions.csv"
GROUND_TRUTH_FILE = INPUT_DIR / "validation_ground_truth.csv"

OUTPUT_DIR = INPUT_DIR
IOU_THRESHOLD = 0.5


def calculate_iou(box1, box2):
    # Intersection coordinates
    x_left = max(box1[0], box2[0])
    y_top = max(box1[1], box2[1])
    x_right = min(box1[2], box2[2])
    y_bottom = min(box1[3], box2[3])

    intersection_width = max(0, x_right - x_left)
    intersection_height = max(0, y_bottom - y_top)

    intersection = intersection_width * intersection_height

    # Box areas
    area1 = max(0, box1[2] - box1[0]) * max(
        0, box1[3] - box1[1]
    )

    area2 = max(0, box2[2] - box2[0]) * max(
        0, box2[3] - box2[1]
    )

    union = area1 + area2 - intersection

    if union <= 0:
        return 0.0

    return intersection / union


# Load files
print("Loading predictions and annotations...")

predictions = pd.read_csv(PREDICTIONS_FILE)
ground_truth = pd.read_csv(GROUND_TRUTH_FILE)

# Normalize image names
predictions["image_key"] = predictions["image_path"].apply(
    lambda x: Path(str(x)).name
)

ground_truth["image_key"] = ground_truth["image_path"].apply(
    lambda x: Path(str(x)).name
)

# Validate image coverage
prediction_images = set(predictions["image_key"])
ground_truth_images = set(ground_truth["image_key"])

if prediction_images != ground_truth_images:
    raise ValueError(
        "Prediction and ground-truth image lists do not match."
    )

tp_records = []
fp_records = []
fn_records = []
image_summary = []

print("\nMatching predicted boxes with actual trees...")

# Process each image separately
for image_name in sorted(ground_truth_images):

    pred = predictions[
        predictions["image_key"] == image_name
    ].copy()

    gt = ground_truth[
        ground_truth["image_key"] == image_name
    ].copy()

    pred = pred.sort_values(
        "score", ascending=False
    ).reset_index(drop=True)

    matched_gt = set()
    image_tp = 0
    image_fp = 0

    # Match predictions in descending confidence order
    for pred_index, pred_row in pred.iterrows():

        pred_box = [
            pred_row["xmin"],
            pred_row["ymin"],
            pred_row["xmax"],
            pred_row["ymax"]
        ]

        best_iou = 0.0
        best_gt_index = None

        for gt_index, gt_row in gt.iterrows():

            if gt_index in matched_gt:
                continue

            gt_box = [
                gt_row["xmin"],
                gt_row["ymin"],
                gt_row["xmax"],
                gt_row["ymax"]
            ]

            iou = calculate_iou(pred_box, gt_box)

            if iou > best_iou:
                best_iou = iou
                best_gt_index = gt_index

        if best_gt_index is not None and best_iou >= IOU_THRESHOLD:

            matched_gt.add(best_gt_index)
            image_tp += 1

            tp_records.append({
                "image_path": image_name,
                "prediction_index": pred_index,
                "ground_truth_index": best_gt_index,
                "confidence": pred_row["score"],
                "IoU": best_iou,
                "pred_xmin": pred_row["xmin"],
                "pred_ymin": pred_row["ymin"],
                "pred_xmax": pred_row["xmax"],
                "pred_ymax": pred_row["ymax"]
            })

        else:

            image_fp += 1

            fp_records.append({
                "image_path": image_name,
                "prediction_index": pred_index,
                "confidence": pred_row["score"],
                "best_IoU": best_iou,
                "pred_xmin": pred_row["xmin"],
                "pred_ymin": pred_row["ymin"],
                "pred_xmax": pred_row["xmax"],
                "pred_ymax": pred_row["ymax"]
            })

    # Unmatched actual trees are false negatives
    image_fn = 0

    for gt_index, gt_row in gt.iterrows():

        if gt_index not in matched_gt:

            image_fn += 1

            fn_records.append({
                "image_path": image_name,
                "ground_truth_index": gt_index,
                "gt_xmin": gt_row["xmin"],
                "gt_ymin": gt_row["ymin"],
                "gt_xmax": gt_row["xmax"],
                "gt_ymax": gt_row["ymax"]
            })

    image_summary.append({
        "image_path": image_name,
        "ground_truth": len(gt),
        "predictions": len(pred),
        "TP": image_tp,
        "FP": image_fp,
        "FN": image_fn
    })


# Convert records to dataframes
tp_df = pd.DataFrame(tp_records)
fp_df = pd.DataFrame(fp_records)
fn_df = pd.DataFrame(fn_records)
summary_df = pd.DataFrame(image_summary)

TP = len(tp_df)
FP = len(fp_df)
FN = len(fn_df)

precision = TP / (TP + FP) if TP + FP else 0
recall = TP / (TP + FN) if TP + FN else 0

# Save results
tp_df.to_csv(OUTPUT_DIR / "true_positives.csv", index=False)
fp_df.to_csv(OUTPUT_DIR / "false_positives.csv", index=False)
fn_df.to_csv(OUTPUT_DIR / "false_negatives.csv", index=False)
summary_df.to_csv(OUTPUT_DIR / "per_image_summary.csv", index=False)

# Print summary
print("\n========== VALIDATION ERROR ANALYSIS ==========")

print("IoU threshold:", IOU_THRESHOLD)
print("Total actual trees:", len(ground_truth))
print("Total predictions:", len(predictions))

print("\nTrue Positives (TP):", TP)
print("False Positives (FP):", FP)
print("False Negatives (FN):", FN)

print("\nCustom matching precision:", round(precision * 100, 2), "%")
print("Custom matching recall:", round(recall * 100, 2), "%")

print("\n========== IMAGES WITH MOST MISSED TREES ==========")

print(
    summary_df.sort_values(
        "FN", ascending=False
    ).head(10).to_string(index=False)
)

print("\n========== FILES SAVED ==========")

for filename in [
    "true_positives.csv",
    "false_positives.csv",
    "false_negatives.csv",
    "per_image_summary.csv"
]:
    print(OUTPUT_DIR / filename)

print("\n========== ANALYSIS COMPLETED ==========")
