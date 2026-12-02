
from pathlib import Path
import cv2
import numpy as np
import random

PROJECT = Path(r"E:\Sejal\panvel-tree-system")

IMAGE_DIR = PROJECT / "datasets/neon_yolo_seg_final/images/train"
LABEL_DIR = PROJECT / "datasets/neon_yolo_seg_final/labels/train"

OUTPUT_DIR = PROJECT / "results/yolo_seg_previews"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

random.seed(42)

# Find training images
images = sorted([
    p for p in IMAGE_DIR.iterdir()
    if p.suffix.lower() in [".tif", ".tiff", ".jpg", ".jpeg", ".png"]
])

print("Training images found:", len(images))

if not images:
    raise RuntimeError("No training images found!")

selected = random.sample(images, min(5, len(images)))

for image_path in selected:

    print("\nProcessing:", image_path.name)

    image = cv2.imread(str(image_path))

    if image is None:
        print("ERROR: Cannot read image")
        continue

    height, width = image.shape[:2]

    label_path = LABEL_DIR / (image_path.stem + ".txt")

    if not label_path.exists():
        print("ERROR: Label missing:", label_path)
        continue

    overlay = image.copy()

    lines = label_path.read_text(
        encoding="utf-8"
    ).strip().splitlines()

    if not lines or lines == [""]:
        print("WARNING: Empty label file")
        continue

    for line in lines:

        values = [float(x) for x in line.split()]

        coords = values[1:]
        points = []

        for i in range(0, len(coords), 2):

            x = int(round(coords[i] * (width - 1)))
            y = int(round(coords[i + 1] * (height - 1)))

            points.append([x, y])

        polygon = np.array(points, dtype=np.int32)

        # Draw filled segmentation mask
        cv2.fillPoly(
            overlay,
            [polygon],
            (0, 255, 0)
        )

        # Draw polygon boundary
        cv2.polylines(
            overlay,
            [polygon],
            True,
            (0, 0, 255),
            2
        )

    result = cv2.addWeighted(
        image, 0.65,
        overlay, 0.35,
        0
    )

    output_path = OUTPUT_DIR / (
        image_path.stem + "_preview.jpg"
    )

    success = cv2.imwrite(str(output_path), result)

    if success:
        print("Saved:", output_path)
    else:
        print("ERROR: Could not save preview")

print("\n========== PREVIEW GENERATION COMPLETE ==========")
print("Output folder:", OUTPUT_DIR)
print("Total preview files:", len(list(OUTPUT_DIR.glob("*_preview.jpg"))))
