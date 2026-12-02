from pathlib import Path
import cv2
import numpy as np
import pandas as pd
from ultralytics import SAM

PROJECT_DIR = Path(__file__).resolve().parent.parent
RGB_DIR = Path(r"E:\Sejal\NeonTreeEvaluation-master\evaluation\RGB")
CSV_DIR = PROJECT_DIR / "data" / "neon" / "training_csv"
OUTPUT_DIR = PROJECT_DIR / "datasets" / "neon_yolo_seg"

WEIGHTS = PROJECT_DIR / "sam2.1_t.pt"

SPLIT_CSVS = {
    "train": CSV_DIR / "train.csv",
    "val": CSV_DIR / "validation.csv",
    "test": CSV_DIR / "test.csv",
}

def main():
    error_file = OUTPUT_DIR / "mask_errors.csv"
    manifest_file = OUTPUT_DIR / "mask_manifest.csv"

    errors = pd.read_csv(error_file)
    manifest = pd.read_csv(manifest_file)

    print("Failed images:", len(errors))
    print("Loading SAM...")
    model = SAM(str(WEIGHTS))

    retry_errors = []

    for split in ["train", "val", "test"]:
        failed_names = errors.loc[
            errors["split"] == split, "image"
        ].dropna().unique()

        if len(failed_names) == 0:
            continue

        df = pd.read_csv(SPLIT_CSVS[split])
        df["image_name"] = df["image_path"].apply(
            lambda p: Path(str(p)).name
        )

        for image_name in failed_names:
            print(f"\nRetrying: {image_name}")

            try:
                image_path = RGB_DIR / image_name
                image = cv2.imread(str(image_path))

                if image is None:
                    raise FileNotFoundError(str(image_path))

                height, width = image.shape[:2]

                rows = df[df["image_name"] == image_name]
                boxes = rows[
                    ["xmin", "ymin", "xmax", "ymax"]
                ].to_numpy(dtype=np.float32)

                boxes[:, [0, 2]] = np.clip(boxes[:, [0, 2]], 0, width)
                boxes[:, [1, 3]] = np.clip(boxes[:, [1, 3]], 0, height)

                valid = (
                    (boxes[:, 2] > boxes[:, 0]) &
                    (boxes[:, 3] > boxes[:, 1])
                )
                boxes = boxes[valid]

                mask_dir = OUTPUT_DIR / "masks" / split
                mask_dir.mkdir(parents=True, exist_ok=True)

                saved = 0

                for mask_id, box in enumerate(boxes):
                    try:
                        result = model.predict(
                            source=image,
                            bboxes=[box.tolist()],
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

                        if np.count_nonzero(mask) == 0:
                            raise ValueError("Generated mask is empty")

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
                            "area_pixels": int(np.count_nonzero(mask))
                        }

                        saved += 1

                    except Exception as exc:
                        retry_errors.append({
                            "split": split,
                            "image": image_name,
                            "mask_id": mask_id,
                            "error": str(exc)
                        })

                manifest.to_csv(manifest_file, index=False)

                print(f"Expected boxes: {len(boxes)}")
                print(f"Masks saved: {saved}")

            except Exception as exc:
                retry_errors.append({
                    "split": split,
                    "image": image_name,
                    "mask_id": "",
                    "error": str(exc)
                })

    pd.DataFrame(retry_errors).to_csv(
        OUTPUT_DIR / "mask_retry_errors.csv",
        index=False
    )

    print("\n========== RETRY COMPLETE ==========")
    print("Total masks in manifest:", len(manifest))
    print("Retry errors:", len(retry_errors))
    print("Manifest:", manifest_file)
    print("Retry errors:", OUTPUT_DIR / "mask_retry_errors.csv")

if __name__ == "__main__":
    main()
