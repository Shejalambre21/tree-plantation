
from pathlib import Path
import cv2
import numpy as np
import pandas as pd
import shutil

# ==========================================
# PROJECT PATHS
# ==========================================

PROJECT = Path(r"E:\Sejal\panvel-tree-system")

RGB_DIR = Path(
    r"E:\Sejal\NeonTreeEvaluation-master\evaluation\RGB"
)

MASK_ROOT = PROJECT / "datasets/neon_yolo_seg/masks"

OUTPUT = PROJECT / "datasets/neon_yolo_seg_final"

TRAIN_CSV = PROJECT / "data/neon/training_csv/train_clean.csv"
VAL_CSV = PROJECT / "data/neon/training_csv/validation.csv"
TEST_CSV = PROJECT / "data/neon/training_csv/test.csv"

AUDIT_CSV = PROJECT / "results/clean_training_mask_audit.csv"


# ==========================================
# CONFIGURATION
# ==========================================

SPLITS = {
    "train": TRAIN_CSV,
    "val": VAL_CSV,
    "test": TEST_CSV
}

MIN_AREA = 3

# Keep polygon points reasonably detailed.
# Simplification is applied relative to contour perimeter.
POLYGON_EPSILON = 0.002


# ==========================================
# LOAD AUDIT
# ==========================================

audit = pd.read_csv(AUDIT_CSV)

if not (audit["status"] == "OK").all():
    raise RuntimeError(
        "Mask audit contains problems. Resolve them before conversion."
    )

audit_lookup = {
    (row.image, int(row.mask_id)): row.mask_path
    for row in audit.itertuples(index=False)
}

print("Verified training masks:", len(audit_lookup))


# ==========================================
# MASK TO YOLO POLYGON
# ==========================================

def mask_to_polygon(mask):

    binary = (mask > 0).astype(np.uint8)

    contours, _ = cv2.findContours(
        binary,
        cv2.RETR_EXTERNAL,
        cv2.CHAIN_APPROX_SIMPLE
    )

    if not contours:
        return None

    # Keep the largest connected component.
    contour = max(contours, key=cv2.contourArea)

    if cv2.contourArea(contour) < MIN_AREA:
        return None

    perimeter = cv2.arcLength(contour, True)

    epsilon = POLYGON_EPSILON * perimeter

    contour = cv2.approxPolyDP(
        contour,
        epsilon,
        True
    )

    points = contour.reshape(-1, 2)

    height, width = binary.shape

    if len(points) < 3:
        return None

    normalized = []

    for x, y in points:
        normalized.extend([
            float(np.clip(x / width, 0, 1)),
            float(np.clip(y / height, 0, 1))
        ])

    return normalized


# ==========================================
# CONVERT EACH SPLIT
# ==========================================

summary = []

for split, csv_path in SPLITS.items():

    print(f"\nProcessing {split} split...")

    df = pd.read_csv(csv_path)

    df["image"] = df["image_path"].apply(
        lambda x: Path(str(x)).name
    )

    df["mask_id"] = (
        df.groupby("image", sort=False).cumcount()
    )

    image_dir = OUTPUT / "images" / split
    label_dir = OUTPUT / "labels" / split

    image_dir.mkdir(parents=True, exist_ok=True)
    label_dir.mkdir(parents=True, exist_ok=True)

    grouped = df.groupby("image", sort=False)

    total_instances = 0
    failed_instances = []
    processed_images = 0

    for image_name, group in grouped:

        source_image = RGB_DIR / image_name

        if not source_image.exists():
            raise FileNotFoundError(source_image)

        image = cv2.imread(str(source_image))

        if image is None:
            raise RuntimeError(
                f"Cannot read image: {source_image}"
            )

        height, width = image.shape[:2]

        # Save original image without resizing.
        destination_image = image_dir / image_name

        shutil.copy2(
            source_image,
            destination_image
        )

        label_lines = []

        for _, row in group.iterrows():

            mask_id = int(row["mask_id"])
            key = (image_name, mask_id)

            # Training masks must be present in audit.
            if split == "train" and key not in audit_lookup:
                failed_instances.append(
                    (image_name, mask_id, "NOT_IN_AUDIT")
                )
                continue

            if split == "train":
                mask_path = Path(audit_lookup[key])
            else:
                mask_path = (
                    MASK_ROOT / split /
                    f"{Path(image_name).stem}_tree_{mask_id:03d}.png"
                )

            if not mask_path.exists():
                failed_instances.append(
                    (image_name, mask_id, "MASK_MISSING")
                )
                continue

            mask = cv2.imread(
                str(mask_path),
                cv2.IMREAD_GRAYSCALE
            )

            if mask is None:
                failed_instances.append(
                    (image_name, mask_id, "MASK_UNREADABLE")
                )
                continue

            if mask.shape != (height, width):
                failed_instances.append(
                    (image_name, mask_id, "DIMENSION_MISMATCH")
                )
                continue

            polygon = mask_to_polygon(mask)

            if polygon is None:
                failed_instances.append(
                    (image_name, mask_id, "INVALID_POLYGON")
                )
                continue

            # YOLO segmentation:
            # class_id x1 y1 x2 y2 x3 y3 ...
            values = [0] + polygon

            label_lines.append(
                " ".join(
                    str(v) if isinstance(v, int)
                    else f"{v:.6f}"
                    for v in values
                )
            )

        label_path = (
            label_dir / f"{Path(image_name).stem}.txt"
        )

        label_path.write_text(
            "\n".join(label_lines),
            encoding="utf-8"
        )

        total_instances += len(label_lines)
        processed_images += 1

    summary.append({
        "split": split,
        "images": processed_images,
        "instances": total_instances,
        "failed": len(failed_instances)
    })

    print("Images:", processed_images)
    print("Instances:", total_instances)
    print("Failed instances:", len(failed_instances))

    if failed_instances:
        print("First problems:", failed_instances[:10])


# ==========================================
# CREATE DATASET YAML
# ==========================================

yaml_content = f"""
path: {OUTPUT.as_posix()}
train: images/train
val: images/val
test: images/test

names:
  0: tree
"""

yaml_path = OUTPUT / "data.yaml"

yaml_path.write_text(
    yaml_content.strip() + "\n",
    encoding="utf-8"
)


# ==========================================
# FINAL SUMMARY
# ==========================================

summary_df = pd.DataFrame(summary)

report_path = PROJECT / "results/yolo_seg_conversion_summary.csv"

summary_df.to_csv(report_path, index=False)

print("\n========== CONVERSION SUMMARY ==========")

print(summary_df.to_string(index=False))

print("\nDataset YAML:", yaml_path)
print("Summary report:", report_path)
print("\nConversion completed.")
python -u .\backend\verify_yolo_seg_labels.py