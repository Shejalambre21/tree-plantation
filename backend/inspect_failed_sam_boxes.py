from pathlib import Path
import pandas as pd

PROJECT = Path(__file__).resolve().parent.parent

ERROR_FILE = PROJECT / "datasets/neon_yolo_seg/mask_retry_errors.csv"

CSV_FILES = {
    "train": PROJECT / "data/neon/training_csv/train.csv",
    "val": PROJECT / "data/neon/training_csv/validation.csv",
}

errors = pd.read_csv(ERROR_FILE)

for _, error in errors.iterrows():
    split = error["split"]
    image = error["image"]
    mask_id = int(error["mask_id"])

    annotations = pd.read_csv(CSV_FILES[split])
    rows = annotations[annotations["image_path"].apply(
        lambda x: Path(str(x)).name == image
    )].reset_index(drop=True)

    box = rows.iloc[mask_id]

    print("\nImage:", image)
    print("Mask ID:", mask_id)
    print(
        "Bounding box:",
        int(box["xmin"]),
        int(box["ymin"]),
        int(box["xmax"]),
        int(box["ymax"])
    )