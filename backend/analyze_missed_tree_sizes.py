
from pathlib import Path
import pandas as pd

PROJECT_DIR = Path(__file__).resolve().parent.parent
INPUT_DIR = PROJECT_DIR / "results" / "validation_error_analysis"

all_gt = pd.read_csv(INPUT_DIR / "validation_ground_truth.csv")
missed = pd.read_csv(INPUT_DIR / "false_negatives.csv")


def add_size_columns(df, prefix):
    df = df.copy()

    df["width"] = df[f"{prefix}xmax"] - df[f"{prefix}xmin"]
    df["height"] = df[f"{prefix}ymax"] - df[f"{prefix}ymin"]
    df["area"] = df["width"] * df["height"]

    return df


# Ground truth CSV has no gt_ prefix
all_gt = add_size_columns(all_gt, "")

# False negatives CSV has gt_ prefix
missed = add_size_columns(missed, "gt_")


print("\n========== TREE SIZE ANALYSIS ==========")

print("\nALL VALIDATION TREES")
print("Count:", len(all_gt))
print(all_gt[["width", "height", "area"]].describe().round(2))

print("\nMISSED TREES")
print("Count:", len(missed))
print(missed[["width", "height", "area"]].describe().round(2))

print("\nMEDIAN AREA COMPARISON")
print("All trees:", round(all_gt["area"].median(), 2))
print("Missed trees:", round(missed["area"].median(), 2))

print("\nMISSED TREE SIZE QUARTILES")
print(
    missed["area"]
    .quantile([0, 0.25, 0.50, 0.75, 1])
    .round(2)
)

output = INPUT_DIR / "missed_tree_sizes.csv"
missed.to_csv(output, index=False)

print("\nSaved:", output)
print("\nAnalysis completed.")
