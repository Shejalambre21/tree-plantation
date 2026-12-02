
from pathlib import Path
import pandas as pd

PROJECT_DIR = Path(__file__).resolve().parent.parent
INPUT_DIR = PROJECT_DIR / "results" / "validation_error_analysis"

all_gt = pd.read_csv(INPUT_DIR / "validation_ground_truth.csv")
missed = pd.read_csv(INPUT_DIR / "false_negatives.csv")

# Match missed annotations to original ground-truth boxes
coordinates = ["xmin", "ymin", "xmax", "ymax"]

for col in coordinates:
    all_gt[col] = pd.to_numeric(all_gt[col]).round(3)
    missed["gt_" + col] = pd.to_numeric(
        missed["gt_" + col]
    ).round(3)

all_gt["width"] = all_gt["xmax"] - all_gt["xmin"]
all_gt["height"] = all_gt["ymax"] - all_gt["ymin"]
all_gt["area"] = all_gt["width"] * all_gt["height"]

all_gt["size_group"] = pd.qcut(
    all_gt["area"],
    q=4,
    labels=["Q1 Smallest", "Q2", "Q3", "Q4 Largest"],
    duplicates="drop"
)

all_gt["was_missed"] = all_gt.set_index(
    ["image_path", "xmin", "ymin", "xmax", "ymax"]
).index.isin(
    pd.MultiIndex.from_frame(
        missed[[
            "image_path",
            "gt_xmin",
            "gt_ymin",
            "gt_xmax",
            "gt_ymax"
        ]].rename(columns={
            "gt_xmin": "xmin",
            "gt_ymin": "ymin",
            "gt_xmax": "xmax",
            "gt_ymax": "ymax"
        })
    )
)

summary = all_gt.groupby(
    "size_group", observed=True
).agg(
    total_trees=("was_missed", "size"),
    missed_trees=("was_missed", "sum")
).reset_index()

summary["detected_trees"] = (
    summary["total_trees"] - summary["missed_trees"]
)

summary["miss_rate_percent"] = (
    summary["missed_trees"] / summary["total_trees"] * 100
).round(2)

summary["recall_percent"] = (
    summary["detected_trees"] / summary["total_trees"] * 100
).round(2)

print("\n========== RECALL BY TREE SIZE ==========")
print(summary.to_string(index=False))

output = INPUT_DIR / "recall_by_tree_size.csv"
summary.to_csv(output, index=False)

print("\nSaved:", output)
