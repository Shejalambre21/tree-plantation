
from pathlib import Path
import cv2
import numpy as np
import pandas as pd
from ultralytics import SAM

PROJECT_DIR = Path(__file__).resolve().parent.parent

RGB_DIR = Path(
    r"E:\Sejal\NeonTreeEvaluation-master\evaluation\RGB"
)

CSV_DIR = PROJECT_DIR / "data" / "neon" / "training_csv"
OUTPUT_DIR = PROJECT_DIR / "datasets" / "neon_yolo_seg"

WEIGHTS = PROJECT_DIR / "sam2.1_t.pt"

ERROR_FILE = OUTPUT_DIR / "mask_retry_errors.csv"
MANIFEST_FILE = OUTPUT_DIR / "mask_manifest.csv"

SPLIT_CSVS = {
    "train": CSV_DIR / "train.csv",
    "val": CSV_DIR / "validation.csv",
}

PADDING = 15


def main():

    errors = pd.read_csv(ERROR_FILE)
    manifest = pd.read_csv(MANIFEST_FILE)

    print("Failed prompts:", len(errors))
    print("Loading SAM 2.1 Tiny...")

    model = SAM(str(WEIGHTS))

    remaining_errors = []

    for _, error in errors.iterrows():

        split = error["split"]
        image_name = error["image"]
        mask_id = int(error["mask_id"])

        print(f"\nRetrying: {image_name}, mask ID: {mask_id}")

        try:
            df = pd.read_csv(SPLIT_CSVS[split])

            df["image_name"] = df["image_path"].apply(
                lambda p: Path(str(p)).name
            )

            rows = df[df["image_name"] == image_name].reset_index(
                drop=True
            )

            if mask_id >= len(rows):
                raise IndexError("Original mask ID not found")

            box = rows.loc[
                mask_id,
                ["xmin", "ymin", "xmax", "ymax"]
            ].to_numpy(dtype=np.float32)

            image_path = RGB_DIR / image_name
            image = cv2.imread(str(image_path))

            if image is None:
                raise FileNotFoundError(str(image_path))

            height, width = image.shape[:2]

            x1, y1, x2, y2 = box

            expanded_box = [
                max(0, x1 - PADDING),
                max(0, y1 - PADDING),
                min(width, x2 + PADDING),
                min(height, y2 + PADDING),
            ]

            print("Original box:", box.tolist())
            print("Expanded box:", expanded_box)

            result = model.predict(
                source=image,
                bboxes=[expanded_box],
                verbose=False,
                save=False
            )

            if not result or result[0].masks is None:
                raise ValueError("No mask returned")

            masks = result[0].masks.data.cpu().numpy()

            if len(masks) == 0:
                raise ValueError("Empty mask output")

            mask = cv2.resize(
                masks[0].astype(np.uint8),
                (width, height),
                interpolation=cv2.INTER_NEAREST
            )

            mask = (mask > 0).astype(np.uint8) * 255

            area = int(np.count_nonzero(mask))

            if area == 0:
                raise ValueError("Generated mask is empty")

            mask_dir = OUTPUT_DIR / "masks" / split
            mask_dir.mkdir(parents=True, exist_ok=True)

            mask_path = mask_dir / (
                f"{Path(image_name).stem}_tree_{mask_id:03d}.png"
            )

            if not cv2.imwrite(str(mask_path), mask):
                raise IOError("Could not save mask")

            manifest = manifest[
                ~(
                    (manifest["split"] == split) &
                    (manifest["image"] == image_name) &
                    (manifest["mask_id"] == mask_id)
                )
            ]

            manifest.loc[len(manifest)] = {
                "split": split,
                "image": image_name,
                "mask_id": mask_id,
                "mask_path": str(mask_path),
                "area_pixels": area
            }

            print("SUCCESS - Mask saved. Area:", area)

        except Exception as exc:

            print("FAILED:", exc)

            remaining_errors.append({
                "split": split,
                "image": image_name,
                "mask_id": mask_id,
                "error": str(exc)
            })

    manifest.to_csv(MANIFEST_FILE, index=False)

    pd.DataFrame(
        remaining_errors,
        columns=["split", "image", "mask_id", "error"]
    ).to_csv(ERROR_FILE, index=False)

    print("\n========== EXPANDED RETRY COMPLETE ==========")
    print("Total masks in manifest:", len(manifest))
    print("Remaining failures:", len(remaining_errors))
    print("Manifest:", MANIFEST_FILE)
    print("Errors:", ERROR_FILE)


if __name__ == "__main__":
    main()
