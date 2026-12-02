from pathlib import Path
import cv2
import pandas as pd
import numpy as np
from ultralytics import SAM

PROJECT_DIR = Path(__file__).resolve().parent.parent
RGB_DIR = Path(r"E:\Sejal\NeonTreeEvaluation-master\evaluation\RGB")
CSV_DIR = PROJECT_DIR / "data" / "neon" / "training_csv"
OUTPUT_DIR = PROJECT_DIR / "datasets" / "neon_yolo_seg"

SPLITS = {
    "train": CSV_DIR / "train.csv",
    "val": CSV_DIR / "validation.csv",
    "test": CSV_DIR / "test.csv",
}

WEIGHTS = PROJECT_DIR / "sam2.1_t.pt"

def main():
    print("Loading SAM 2.1 Tiny...")
    model = SAM(str(WEIGHTS))

    manifest = []
    errors = []

    for split, csv_path in SPLITS.items():
        print(f"\n========== {split.upper()} ==========")

        df = pd.read_csv(csv_path)
        image_names = df["image_path"].apply(
            lambda p: Path(str(p)).name
        ).unique()

        mask_dir = OUTPUT_DIR / "masks" / split
        mask_dir.mkdir(parents=True, exist_ok=True)

        for image_index, image_name in enumerate(image_names, start=1):
            image_path = RGB_DIR / image_name

            print(f"[{image_index}/{len(image_names)}] {image_name}")

            try:
                image = cv2.imread(str(image_path))
                if image is None:
                    raise FileNotFoundError(f"Cannot read image: {image_path}")

                height, width = image.shape[:2]

                rows = df[
                    df["image_path"].apply(
                        lambda p: Path(str(p)).name
                    ) == image_name
                ]

                boxes = rows[["xmin", "ymin", "xmax", "ymax"]].to_numpy(
                    dtype=np.float32
                )

                boxes[:, [0, 2]] = np.clip(boxes[:, [0, 2]], 0, width)
                boxes[:, [1, 3]] = np.clip(boxes[:, [1, 3]], 0, height)

                valid = (
                    (boxes[:, 2] > boxes[:, 0]) &
                    (boxes[:, 3] > boxes[:, 1])
                )
                boxes = boxes[valid]

                if len(boxes) == 0:
                    raise ValueError("No valid bounding boxes")

                results = model.predict(
                    source=image,
                    bboxes=boxes.tolist(),
                    conf=0.0,
                    verbose=False,
                    save=False
                )

                if not results or results[0].masks is None:
                    raise ValueError("SAM returned no masks")

                masks = results[0].masks.data.cpu().numpy()

                if len(masks) != len(boxes):
                    raise ValueError(
                        f"Expected {len(boxes)} masks, got {len(masks)}"
                    )

                saved = 0

                for mask_index, mask in enumerate(masks):
                    mask = cv2.resize(
                        mask.astype(np.uint8),
                        (width, height),
                        interpolation=cv2.INTER_NEAREST
                    )

                    mask = (mask > 0).astype(np.uint8) * 255

                    if np.count_nonzero(mask) == 0:
                        errors.append({
                            "split": split,
                            "image": image_name,
                            "mask_id": mask_index,
                            "error": "Empty mask"
                        })
                        continue

                    mask_path = mask_dir / (
                        f"{Path(image_name).stem}_tree_{mask_index:03d}.png"
                    )

                    if not cv2.imwrite(str(mask_path), mask):
                        raise IOError(f"Could not save {mask_path}")

                    manifest.append({
                        "split": split,
                        "image": image_name,
                        "mask_id": mask_index,
                        "mask_path": str(mask_path),
                        "area_pixels": int(np.count_nonzero(mask))
                    })
                    saved += 1

                print(f"  Boxes: {len(boxes)} | Masks saved: {saved}")

            except Exception as exc:
                print(f"  ERROR: {exc}")
                errors.append({
                    "split": split,
                    "image": image_name,
                    "mask_id": "",
                    "error": str(exc)
                })

            # Save progress after each image
            pd.DataFrame(manifest).to_csv(
                OUTPUT_DIR / "mask_manifest.csv", index=False
            )
            pd.DataFrame(errors).to_csv(
                OUTPUT_DIR / "mask_errors.csv", index=False
            )

    print("\n========== COMPLETE ==========")
    print("Images processed:", len(set(x["split"] + "|" + x["image"] for x in manifest)))
    print("Masks saved:", len(manifest))
    print("Errors:", len(errors))
    print("Output:", OUTPUT_DIR)

if __name__ == "__main__":
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    main()
