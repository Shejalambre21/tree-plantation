
from pathlib import Path
import pandas as pd

PROJECT_DIR = Path(__file__).resolve().parent.parent

TRAIN_CSV = PROJECT_DIR / "data" / "neon" / "training_csv" / "train.csv"
VAL_CSV = PROJECT_DIR / "results" / "validation_error_analysis" / "validation_ground_truth.csv"

train = pd.read_csv(TRAIN_CSV)
val = pd.read_csv(VAL_CSV)

def prepare(df):
    df = df.copy()
    df["area"] = (
        (df["xmax"] - df["xmin"]) *
        (df["ymax"] - df["ymin"])
    )
    return df

train = prepare(train)
val = prepare(val)

# Use validation quartiles as common size boundaries
q1 = val["area"].quantile(0.25)
q2 = val["area"].quantile(0.50)
q3 = val["area"].quantile(0.75)

bins = [-float("inf"), q1, q2, q3, float("inf")]
labels = ["Q1 Smallest", "Q2", "Q3", "Q4 Largest"]

train["size_group"] = pd.cut(
    train["area"], bins=bins, labels=labels
)

val["size_group"] = pd.cut(
    val["area"], bins=bins, labels=labels
)

train_counts = train["size_group"].value_counts().reindex(labels)
val_counts = val["size_group"].value_counts().reindex(labels)

result = pd.DataFrame({
    "size_group": labels,
    "train_trees": train_counts.values,
    "train_percent": (train_counts / len(train) * 100).round(2).values,
    "validation_trees": val_counts.values,
    "validation_percent": (val_counts / len(val) * 100).round(2).values
})

print("\n========== TRAIN VS VALIDATION TREE SIZES ==========")
print("Training trees:", len(train))
print("Validation trees:", len(val))
print("Validation area boundaries:", round(q1, 2), round(q2, 2), round(q3, 2))
print(result.to_string(index=False))

output = PROJECT_DIR / "results" / "validation_error_analysis" / "train_validation_size_comparison.csv"
result.to_csv(output, index=False)

print("\nSaved:", output)
