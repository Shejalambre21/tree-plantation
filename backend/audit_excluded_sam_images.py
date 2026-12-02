
from pathlib import Path
import pandas as pd

PROJECT = Path(r"E:\Sejal\panvel-tree-system")

files = {
    "train": PROJECT / "data/neon/training_csv/train.csv",
    "validation": PROJECT / "data/neon/training_csv/validation.csv",
    "test": PROJECT / "data/neon/training_csv/test.csv",
}

excluded = [
    "MLBS_069_2018.tif",
    "OSBS_032_2019.tif",
    "SERC_004_2019.tif",
    "SJER_058_2018.tif",
    "TALL_043_2019.tif",
]

for split, csv_path in files.items():
    df = pd.read_csv(csv_path)
    df["filename"] = df["image_path"].apply(
        lambda x: Path(str(x)).name
    )

    print(f"\n========== {split.upper()} ==========")

    for name in excluded:
        rows = df[df["filename"] == name]
        if not rows.empty:
            print(f"{name}: {len(rows)} annotations")
