
from pathlib import Path
import pandas as pd
import cv2
import numpy as np
import sys

PROJECT = Path(r"E:\Sejal\panvel-tree-system")
RGB_DIR = Path(r"E:\Sejal\NeonTreeEvaluation-master\evaluation\RGB")
MANIFEST = PROJECT / "datasets/neon_yolo_seg/mask_manifest.csv"
OUTPUT = PROJECT / "results/niwo_mask_inspection"

OUTPUT.mkdir(parents=True, exist_ok=True)

if len(sys.argv) != 3:
    print("Usage: python inspect_niwo_mask.py IMAGE_NAME MASK_ID")
    sys.exit(1)

image_name = sys.argv[1]
mask_id = int(sys.argv[2])

df = pd.read_csv(MANIFEST)

rows = df[
    (df["image"] == image_name) &
    (df["mask_id"] == mask_id)
]

if len(rows) != 1:
    print("ERROR: Expected exactly one matching mask")
    print("Matches:", len(rows))
    sys.exit(1)

image = cv2.imread(str(RGB_DIR / image_name))

if image is None:
    print("ERROR: Original image could not be read")
    sys.exit(1)

mask_path = Path(str(rows.iloc[0]["mask_path"]))

if not mask_path.is_absolute():
    mask_path = PROJECT / mask_path

mask = cv2.imread(str(mask_path), cv2.IMREAD_GRAYSCALE)

if mask is None:
    print("ERROR: Mask could not be read")
    sys.exit(1)

if mask.shape != image.shape[:2]:
    print("ERROR: Image and mask dimensions differ")
    sys.exit(1)

binary = mask > 0

overlay = image.copy()
overlay[binary] = (
    0.4 * overlay[binary] +
    0.6 * np.array([0, 255, 255])
).astype(np.uint8)

contours, _ = cv2.findContours(
    binary.astype(np.uint8),
    cv2.RETR_EXTERNAL,
    cv2.CHAIN_APPROX_SIMPLE
)

cv2.drawContours(overlay, contours, -1, (0, 0, 255), 2)

output_name = f"{Path(image_name).stem}_mask_{mask_id}"

cv2.imwrite(
    str(OUTPUT / f"{output_name}_overlay.jpg"),
    overlay
)

cv2.imwrite(
    str(OUTPUT / f"{output_name}_binary.png"),
    (binary.astype(np.uint8) * 255)
)

print("Image:", image_name)
print("Mask ID:", mask_id)
print("Mask area:", int(binary.sum()), "pixels")
print("Image dimensions:", image.shape[:2])
print("Mask dimensions:", mask.shape)
print("Saved inspection files:", OUTPUT)
