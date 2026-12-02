from pathlib import Path
import pandas as pd
import numpy as np
import cv2
from ultralytics import SAM

PROJECT = Path(__file__).resolve().parent.parent

RGB_DIR = Path(
    r"E:\Sejal\NeonTreeEvaluation-master\evaluation\RGB"
)

CSV_PATH = (
    PROJECT / "data" / "neon" /
    "training_csv" / "train.csv"
)

OUT_DIR = PROJECT / "results" / "sam_mask_diagnostics"
MASK_DIR = OUT_DIR / "individual_masks"

OUT_DIR.mkdir(parents=True, exist_ok=True)
MASK_DIR.mkdir(parents=True, exist_ok=True)

df = pd.read_csv(CSV_PATH)

selected_names = [
    "2018_SJER_3_252000_4106000_image_326.tif",
    "2018_SJER_3_253000_4104000_image_637.tif",
    "2018_SJER_3_252000_4107000_image_477.tif",
    "SJER_003_2018.tif",
    "SJER_010_2018.tif",
    "SJER_063_2018.tif",
    "2018_SJER_3_255000_4108000_image_93.tif",
    "SJER_025_2018.tif",
    "DSNY_012_2018.tif",
    "2018_TEAK_3_314000_4099000_image_334.tif"
]

print("Loading SAM 2.1 Tiny...")
sam = SAM("sam2.1_t.pt")

report = []

for image_index, name in enumerate(selected_names, start=1):

    print(f"\nProcessing {image_index}/10: {name}")

    image_path = RGB_DIR / name

    if not image_path.exists():
        print("Image missing:", image_path)
        continue

    rows = df[df["image_path"] == name]

    if rows.empty:
        print("Annotations not found")
        continue

    boxes = rows[
        ["xmin", "ymin", "xmax", "ymax"]
    ].to_numpy(dtype=np.float32)

    image = cv2.imread(str(image_path))

    if image is None:
        print("Could not read image")
        continue

    height, width = image.shape[:2]

    results = sam(str(image_path), bboxes=boxes)
    result = results[0]

    if result.masks is None:
        print("No masks generated")
        continue

    masks = result.masks.data.cpu().numpy()

    image_folder = MASK_DIR / f"image_{image_index:02d}"
    image_folder.mkdir(parents=True, exist_ok=True)

    for mask_index, mask in enumerate(masks):

        if mask.shape != (height, width):
            mask = cv2.resize(
                mask.astype(np.float32),
                (width, height),
                interpolation=cv2.INTER_NEAREST
            )

        binary = (mask > 0.5).astype(np.uint8)

        area = int(binary.sum())
        image_fraction = area / (height * width)

        x1, y1, x2, y2 = boxes[mask_index]

        x1 = max(0, min(width, int(np.floor(x1))))
        y1 = max(0, min(height, int(np.floor(y1))))
        x2 = max(0, min(width, int(np.ceil(x2))))
        y2 = max(0, min(height, int(np.ceil(y2))))

        box_area = max(0, x2 - x1) * max(0, y2 - y1)

        box_region = np.zeros_like(binary)
        box_region[y1:y2, x1:x2] = 1

        inside_area = int((binary * box_region).sum())

        outside_area = area - inside_area

        mask_inside_box_ratio = (
            inside_area / area if area > 0 else 0
        )

        box_coverage = (
            inside_area / box_area if box_area > 0 else 0
        )

        number_of_components, labels, stats, centroids = (
            cv2.connectedComponentsWithStats(binary, 8)
        )

        component_count = number_of_components - 1

        if area > 0:
            ys, xs = np.where(binary > 0)
            mask_width = int(xs.max() - xs.min() + 1)
            mask_height = int(ys.max() - ys.min() + 1)
        else:
            mask_width = 0
            mask_height = 0

        flags = []

        if area == 0:
            flags.append("EMPTY")

        if 0 < area < 20:
            flags.append("VERY_SMALL")

        if image_fraction > 0.40:
            flags.append("VERY_LARGE")

        if mask_inside_box_ratio < 0.50 and area > 0:
            flags.append("MOSTLY_OUTSIDE_PROMPT_BOX")

        if component_count > 1:
            flags.append("MULTIPLE_COMPONENTS")

        mask_filename = (
            f"mask_{mask_index + 1:03d}.png"
        )

        mask_path = image_folder / mask_filename

        cv2.imwrite(
            str(mask_path),
            binary * 255
        )

        report.append({
            "image": name,
            "mask_id": mask_index,
            "mask_area_pixels": area,
            "image_area_fraction": round(image_fraction, 5),
            "prompt_box_area": box_area,
            "mask_inside_prompt_box_pixels": inside_area,
            "mask_outside_prompt_box_pixels": outside_area,
            "mask_inside_box_ratio": round(
                mask_inside_box_ratio, 4
            ),
            "prompt_box_coverage": round(
                box_coverage, 4
            ),
            "connected_components": component_count,
            "mask_width": mask_width,
            "mask_height": mask_height,
            "quality_flags": ";".join(flags) if flags else "CHECK_VISUALLY",
            "mask_file": str(mask_path)
        })

        print(
            f"Mask {mask_index + 1}: "
            f"area={area}, "
            f"components={component_count}, "
            f"flags={flags}"
        )

report_df = pd.DataFrame(report)

csv_path = OUT_DIR / "mask_quality_report.csv"
report_df.to_csv(csv_path, index=False)

print("\n========== DIAGNOSTIC SUMMARY ==========")
print("Total masks:", len(report_df))
print("Images:", report_df["image"].nunique())
print("Empty masks:", (report_df["mask_area_pixels"] == 0).sum())
print("Very small masks:", report_df["quality_flags"].str.contains("VERY_SMALL").sum())
print("Very large masks:", report_df["quality_flags"].str.contains("VERY_LARGE").sum())
print("Multiple-component masks:", report_df["quality_flags"].str.contains("MULTIPLE_COMPONENTS").sum())

print("\nReport saved:", csv_path)
print("Individual masks saved:", MASK_DIR)
print("\nDiagnostic test completed.")
