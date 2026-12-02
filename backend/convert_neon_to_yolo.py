from pathlib import Path
import shutil
import pandas as pd
from PIL import Image

PROJECT = Path(__file__).resolve().parent.parent
RGB_DIR = Path(r"E:\Sejal\NeonTreeEvaluation-master\evaluation\RGB")
CSV_DIR = PROJECT / "data" / "neon" / "training_csv"
OUT_DIR = PROJECT / "datasets" / "neon_yolo"

SPLITS = {
    "train": "train.csv",
    "val": "validation.csv",
    "test": "test.csv",
}

for split, csv_name in SPLITS.items():
    print(f"\nProcessing {split}...")

    df = pd.read_csv(CSV_DIR / csv_name)
    df["image_path"] = df["image_path"].astype(str).str.strip()

    image_dir = OUT_DIR / "images" / split
    label_dir = OUT_DIR / "labels" / split
    image_dir.mkdir(parents=True, exist_ok=True)
    label_dir.mkdir(parents=True, exist_ok=True)

    image_count = 0
    box_count = 0
    errors = []

    for image_name, group in df.groupby("image_path"):
        source = RGB_DIR / image_name

        if not source.is_file():
            errors.append(f"Missing image: {image_name}")
            continue

        try:
            with Image.open(source) as image:
                width, height = image.size

            lines = []

            for _, row in group.iterrows():
                xmin = float(row["xmin"])
                ymin = float(row["ymin"])
                xmax = float(row["xmax"])
                ymax = float(row["ymax"])

                if not (0 <= xmin < xmax <= width and
                        0 <= ymin < ymax <= height):
                    errors.append(f"Invalid box in {image_name}")
                    continue

                x_center = ((xmin + xmax) / 2) / width
                y_center = ((ymin + ymax) / 2) / height
                box_width = (xmax - xmin) / width
                box_height = (ymax - ymin) / height

                lines.append(
                    f"0 {x_center:.6f} {y_center:.6f} "
                    f"{box_width:.6f} {box_height:.6f}"
                )

            if not lines:
                continue

            shutil.copy2(source, image_dir / source.name)

            label_file = label_dir / f"{source.stem}.txt"
            label_file.write_text(
                "\n".join(lines) + "\n", encoding="utf-8"
            )

            image_count += 1
            box_count += len(lines)

        except Exception as error:
            errors.append(f"{image_name}: {error}")

    print(f"Images copied: {image_count}")
    print(f"YOLO labels created: {box_count}")
    print(f"Errors: {len(errors)}")

    for error in errors[:10]:
        print("ERROR:", error)

print("\nDataset conversion finished.")
print("Output:", OUT_DIR)
