
from pathlib import Path
import pandas as pd

PROJECT = Path(r"E:\Sejal\panvel-tree-system")

INPUT = PROJECT / "data/neon/training_csv/train.csv"
OUTPUT = PROJECT / "data/neon/training_csv/train_clean.csv"

excluded_images = {
    "MLBS_069_2018.tif",
    "OSBS_032_2019.tif",
    "SERC_004_2019.tif",
    "SJER_058_2018.tif",
    "TALL_043_2019.tif",
}

df = pd.read_csv(INPUT)

df["filename"] = df["image_path"].apply(
    lambda x: Path(str(x)).name
)

clean = df[~df["filename"].isin(excluded_images)].copy()

clean = clean.drop(columns=["filename"])

clean.to_csv(OUTPUT, index=False)

print("========== CLEAN TRAINING DATASET ==========")
print("Original images:", df["image_path"].nunique())
print("Remaining images:", clean["image_path"].nunique())
print("Excluded images:", df["image_path"].nunique() - clean["image_path"].nunique())
print("Original annotations:", len(df))
print("Remaining annotations:", len(clean))
print("Saved:", OUTPUT)
