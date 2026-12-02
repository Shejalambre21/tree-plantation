from pathlib import Path
import pandas as pd
import cv2
import numpy as np

PROJECT = Path(__file__).resolve().parent.parent

RGB_DIR = Path(
    r"E:\Sejal\NeonTreeEvaluation-master\evaluation\RGB"
)

REPORT = PROJECT / "results/sam_mask_diagnostics/mask_quality_report.csv"
CSV = PROJECT / "data/neon/training_csv/train.csv"

OUT = PROJECT / "results/sam_complete_overlays"
OUT.mkdir(parents=True, exist_ok=True)

report = pd.read_csv(REPORT)
annotations = pd.read_csv(CSV)

images = [
    "SJER_063_2018.tif",
    "SJER_025_2018.tif"
]

for name in images:

    print("\nProcessing:", name)

    image = cv2.imread(str(RGB_DIR / name))

    if image is None:
        print("Image not found")
        continue

    overlay = image.copy()

    masks = report[report["image"] == name]
    boxes = annotations[annotations["image_path"] == name]

    for _, row in masks.iterrows():

        mask = cv2.imread(
            str(row["mask_file"]),
            cv2.IMREAD_GRAYSCALE
        )

        if mask is None:
            continue

        binary = mask > 127
        mask_id = int(row["mask_id"])

        # Different color for every tree
        color = (
            int((mask_id * 73 + 80) % 255),
            int((mask_id * 137 + 100) % 255),
            int((mask_id * 193 + 150) % 255)
        )

        overlay[binary] = (
            0.45 * overlay[binary] +
            0.55 * np.array(color)
        ).astype(np.uint8)

    # Draw every original tree bounding box
    for index, box in boxes.reset_index(drop=True).iterrows():

        x1 = int(box["xmin"])
        y1 = int(box["ymin"])
        x2 = int(box["xmax"])
        y2 = int(box["ymax"])

        cv2.rectangle(
            overlay,
            (x1, y1),
            (x2, y2),
            (255, 255, 255),
            1
        )

        cv2.putText(
            overlay,
            str(index),
            (x1, max(12, y1 - 3)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.4,
            (255, 255, 255),
            1
        )

    output = OUT / f"{Path(name).stem}_all_masks.jpg"

    cv2.imwrite(str(output), overlay)

    print("Annotations:", len(boxes))
    print("Masks:", len(masks))
    print("Saved:", output)

print("\nAll-mask overlays completed.")
