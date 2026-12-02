
from pathlib import Path
import cv2
import pandas as pd
import numpy as np

PROJECT = Path(__file__).resolve().parent.parent
RGB_DIR = Path(r"E:\Sejal\NeonTreeEvaluation-master\evaluation\RGB")

ERROR_FILE = PROJECT / "datasets/neon_yolo_seg/mask_retry_errors.csv"
OUT_DIR = PROJECT / "results" / "sam_remaining_failures"

OUT_DIR.mkdir(parents=True, exist_ok=True)

errors = pd.read_csv(ERROR_FILE)

CSV_FILES = {
    "train": PROJECT / "data/neon/training_csv/train.csv",
    "val": PROJECT / "data/neon/training_csv/validation.csv",
}

for _, error in errors.iterrows():

    split = error["split"]
    image_name = error["image"]
    mask_id = int(error["mask_id"])

    annotations = pd.read_csv(CSV_FILES[split])
    annotations["image_name"] = annotations["image_path"].apply(
        lambda p: Path(str(p)).name
    )

    rows = annotations[
        annotations["image_name"] == image_name
    ].reset_index(drop=True)

    box = rows.loc[
        mask_id, ["xmin", "ymin", "xmax", "ymax"]
    ].astype(int).tolist()

    image = cv2.imread(str(RGB_DIR / image_name))

    if image is None:
        print("Could not read:", image_name)
        continue

    x1, y1, x2, y2 = box

    # Show the tree and surrounding area.
    margin = 55
    left = max(0, x1 - margin)
    top = max(0, y1 - margin)
    right = min(image.shape[1], x2 + margin)
    bottom = min(image.shape[0], y2 + margin)

    crop = image[top:bottom, left:right].copy()

    # Original annotation box: red.
    cv2.rectangle(
        crop,
        (x1-left, y1-top),
        (x2-left, y2-top),
        (0, 0, 255),
        2
    )

    crop = cv2.resize(crop, (320, 320))

    output_name = (
        f"{Path(image_name).stem}_mask_{mask_id}.jpg"
    )

    cv2.imwrite(str(OUT_DIR / output_name), crop)

    print("Saved:", output_name)

print("\nReview images saved in:", OUT_DIR)
