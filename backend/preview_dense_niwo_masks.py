
from pathlib import Path
import pandas as pd
import cv2
import numpy as np
import colorsys

PROJECT = Path(r"E:\Sejal\panvel-tree-system")
RGB_DIR = Path(r"E:\Sejal\NeonTreeEvaluation-master\evaluation\RGB")

MANIFEST = PROJECT / "datasets/neon_yolo_seg/mask_manifest.csv"
OUTPUT = PROJECT / "results/niwo_mask_previews"

OUTPUT.mkdir(parents=True, exist_ok=True)

IMAGE_NAMES = [
    "NIWO_002_2018.tif",
    "NIWO_014_2018.tif",
    "NIWO_001_2018.tif",
    "NIWO_017_2018.tif",
    "NIWO_015_2018.tif",
]

df = pd.read_csv(MANIFEST)

for name in IMAGE_NAMES:
    print(f"\nProcessing: {name}")

    image_path = RGB_DIR / name
    image = cv2.imread(str(image_path))

    if image is None:
        print("ERROR: Could not read original image")
        continue

    overlay = image.copy()
    rows = df[df["image"] == name]

    valid = 0
    errors = 0

    for _, row in rows.iterrows():
        mask_path = Path(str(row["mask_path"]))

        if not mask_path.is_absolute():
            mask_path = PROJECT / mask_path

        if not mask_path.exists():
            print("Missing:", mask_path)
            errors += 1
            continue

        mask = cv2.imread(
            str(mask_path),
            cv2.IMREAD_GRAYSCALE
        )

        if mask is None or mask.shape != image.shape[:2]:
            print("Invalid mask:", mask_path.name)
            errors += 1
            continue

        binary = mask > 0

        if not binary.any():
            errors += 1
            continue

        mask_id = int(row["mask_id"])

        hue = (valid * 0.61803398875) % 1
        rgb = colorsys.hsv_to_rgb(hue, 0.85, 1.0)
        color = tuple(int(v * 255) for v in rgb[::-1])

        overlay[binary] = (
            0.55 * overlay[binary]
            + 0.45 * np.array(color)
        ).astype(np.uint8)

        contours, _ = cv2.findContours(
            binary.astype(np.uint8),
            cv2.RETR_EXTERNAL,
            cv2.CHAIN_APPROX_SIMPLE
        )

        cv2.drawContours(overlay, contours, -1, color, 1)

        moments = cv2.moments(binary.astype(np.uint8))

        if moments["m00"] > 0:
            cx = int(moments["m10"] / moments["m00"])
            cy = int(moments["m01"] / moments["m00"])

            cv2.putText(
                overlay,
                str(mask_id),
                (cx, cy),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.35,
                (255, 255, 255),
                1,
                cv2.LINE_AA
            )

        valid += 1

    output_path = OUTPUT / (
        Path(name).stem + "_preview.jpg"
    )

    cv2.imwrite(str(output_path), overlay)

    print("Annotations:", len(rows))
    print("Valid masks:", valid)
    print("Errors:", errors)
    print("Saved:", output_path)

print("\nALL PREVIEWS GENERATED")
