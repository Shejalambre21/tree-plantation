from pathlib import Path
import pandas as pd
import cv2
import numpy as np
from PIL import Image, ImageDraw

PROJECT = Path(__file__).resolve().parent.parent

RGB_DIR = Path(
    r"E:\Sejal\NeonTreeEvaluation-master\evaluation\RGB"
)

REPORT = (
    PROJECT / "results" / "sam_mask_diagnostics" /
    "mask_quality_report.csv"
)

TRAIN_CSV = (
    PROJECT / "data" / "neon" /
    "training_csv" / "train.csv"
)

OUTPUT = PROJECT / "results" / "sam_visual_inspection"

OUTPUT.mkdir(parents=True, exist_ok=True)

report = pd.read_csv(REPORT)
annotations = pd.read_csv(TRAIN_CSV)

TILE = 180
ROW_HEIGHT = 220
ROWS_PER_PAGE = 6

print("Total masks:", len(report))
print("Preparing visual inspection sheets...")

for image_index, (image_name, group) in enumerate(
    report.groupby("image", sort=False), start=1
):

    print("\nProcessing:", image_name)

    image_path = RGB_DIR / image_name
    original = cv2.imread(str(image_path))

    if original is None:
        print("Could not read image:", image_path)
        continue

    original = cv2.cvtColor(original, cv2.COLOR_BGR2RGB)
    height, width = original.shape[:2]

    image_annotations = annotations[
        annotations["image_path"] == image_name
    ].reset_index(drop=True)

    group = group.sort_values("mask_id").reset_index(drop=True)

    total_masks = len(group)

    for page_start in range(0, total_masks, ROWS_PER_PAGE):

        page_group = group.iloc[
            page_start:page_start + ROWS_PER_PAGE
        ]

        page_number = page_start // ROWS_PER_PAGE + 1

        canvas = Image.new(
            "RGB",
            (TILE * 2 + 40, 60 + ROW_HEIGHT * len(page_group)),
            "white"
        )

        draw = ImageDraw.Draw(canvas)

        draw.text(
            (10, 15),
            f"{image_name} | Page {page_number} | "
            f"Masks {page_start + 1}-{page_start + len(page_group)}",
            fill="black"
        )

        for row_number, (_, row) in enumerate(
            page_group.iterrows()
        ):

            mask_id = int(row["mask_id"])
            mask_path = Path(row["mask_file"])

            if not mask_path.exists():
                print("Missing mask:", mask_path)
                continue

            mask = cv2.imread(
                str(mask_path),
                cv2.IMREAD_GRAYSCALE
            )

            if mask is None:
                continue

            binary = (mask > 127).astype(np.uint8)

            overlay = original.copy()

            # Highlight this individual tree mask in green
            green = np.zeros_like(overlay)
            green[:, :, 1] = 255

            selected = binary > 0

            overlay[selected] = (
                0.45 * overlay[selected] +
                0.55 * green[selected]
            ).astype(np.uint8)

            # Draw the original annotated bounding box
            if mask_id < len(image_annotations):

                box = image_annotations.iloc[mask_id]

                x1 = int(box["xmin"])
                y1 = int(box["ymin"])
                x2 = int(box["xmax"])
                y2 = int(box["ymax"])

                cv2.rectangle(
                    overlay,
                    (x1, y1),
                    (x2, y2),
                    (255, 0, 0),
                    2
                )

            overlay_image = Image.fromarray(overlay)
            mask_image = Image.fromarray(binary * 255)

            overlay_image = overlay_image.resize(
                (TILE, TILE)
            )

            mask_image = mask_image.resize(
                (TILE, TILE),
                Image.Resampling.NEAREST
            )

            y = 55 + row_number * ROW_HEIGHT

            draw.text(
                (10, y),
                f"Mask ID: {mask_id} | "
                f"Area: {int(row['mask_area_pixels'])} px | "
                f"Components: {int(row['connected_components'])}",
                fill="black"
            )

            canvas.paste(overlay_image, (10, y + 22))
            canvas.paste(mask_image, (TILE + 25, y + 22))

            draw.text(
                (10, y + 204),
                "Original + mask + blue box",
                fill="black"
            )

            draw.text(
                (TILE + 25, y + 204),
                "Binary mask",
                fill="black"
            )

        output_name = (
            f"image_{image_index:02d}_page_{page_number:02d}.jpg"
        )

        canvas.save(OUTPUT / output_name, quality=95)
        print("Saved:", output_name)

print("\n========== COMPLETED ==========")
print("Total masks:", len(report))
print("Output folder:", OUTPUT)
