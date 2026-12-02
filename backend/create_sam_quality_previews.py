from pathlib import Path
import pandas as pd
import cv2
import numpy as np
import colorsys

PROJECT = Path(r"E:\Sejal\panvel-tree-system")
RGB = Path(r"E:\Sejal\NeonTreeEvaluation-master\evaluation\RGB")
MANIFEST = PROJECT / "datasets/neon_yolo_seg/mask_manifest.csv"
OUTPUT = PROJECT / "results/sam_quality_previews"

OUTPUT.mkdir(parents=True, exist_ok=True)

names = [
    "TEAK_052_2018.tif",
    "MLBS_064_2018.tif",
    "OSBS_011_2019.tif"
]

df = pd.read_csv(MANIFEST)

for name in names:
    print("\nProcessing:", name)

    image_path = RGB / name
    image = cv2.imread(str(image_path))

    if image is None:
        print("ERROR: Original image could not be read")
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
            print("Missing mask:", mask_path)
            errors += 1
            continue

        mask = cv2.imread(str(mask_path), cv2.IMREAD_GRAYSCALE)

        if mask is None or mask.shape != image.shape[:2]:
            print("Invalid mask dimensions:", mask_path.name)
            errors += 1
            continue

        binary = mask > 0

        if not binary.any():
            print("Empty mask:", mask_path.name)
            errors += 1
            continue

        hue = (valid * 0.61803398875) % 1
        rgb = colorsys.hsv_to_rgb(hue, 0.85, 1.0)
        color = tuple(int(v * 255) for v in rgb[::-1])

        overlay[binary] = (
            0.55 * overlay[binary] + 0.45 * np.array(color)
        ).astype(np.uint8)

        contours, _ = cv2.findContours(
            binary.astype(np.uint8),
            cv2.RETR_EXTERNAL,
            cv2.CHAIN_APPROX_SIMPLE
        )

        cv2.drawContours(overlay, contours, -1, color, 1)
        valid += 1

    output_path = OUTPUT / (Path(name).stem + "_SAM_preview.jpg")
    cv2.imwrite(str(output_path), overlay)

    print("Annotations:", len(rows))
    print("Valid masks:", valid)
    print("Errors:", errors)
    print("Saved:", output_path)

print("\nPREVIEW GENERATION FINISHED")
print("Output folder:", OUTPUT)
