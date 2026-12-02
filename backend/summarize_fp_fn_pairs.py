
from pathlib import Path
import pandas as pd

PROJECT_DIR = Path(__file__).resolve().parent.parent

INPUT_FILE = (
    PROJECT_DIR
    / "results"
    / "validation_error_analysis"
    / "fp_fn_overlap_analysis.csv"
)

df = pd.read_csv(INPUT_FILE)

close = df[df["best_iou"] >= 0.30].copy()

print("\n========== UNIQUE FP-FN ANALYSIS ==========")

print("Total close FP predictions:", len(close))

print(
    "Unique missed-tree annotations:",
    close["nearest_fn_index"].nunique()
)

print(
    "Unique images:",
    close["image_path"].nunique()
)

print("\nMissed annotations with multiple nearby predictions:")

counts = (
    close.groupby(["image_path", "nearest_fn_index"])
    .agg(
        nearby_predictions=("fp_index", "count"),
        highest_iou=("best_iou", "max")
    )
    .reset_index()
)

duplicates = counts[counts["nearby_predictions"] > 1]

print(duplicates.to_string(index=False))

print("\n========== SUMMARY ==========")
print("Unique FP-FN pairs:", len(counts))
print("Repeated FN annotations:", len(duplicates))
print("\nAnalysis completed.")
