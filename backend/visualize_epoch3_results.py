
from pathlib import Path
import pandas as pd
from PIL import Image, ImageDraw

PROJECT_DIR = Path(r"E:\Sejal\panvel-tree-system")

IMAGE_DIR = PROJECT_DIR / "data" / "unseen_images" / "neon"
CSV_PATH = PROJECT_DIR / "results" / "unseen_epoch3" / "epoch3_unseen_predictions.csv"
OUTPUT_DIR = PROJECT_DIR / "results" / "unseen_epoch3" / "annotated_images"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

df = pd.read_csv(CSV_PATH)

if df.empty:
    raise RuntimeError("Prediction CSV is empty.")

print("Prediction columns:", list(df.columns))
print("Total prediction boxes:", len(df))

required = ["xmin", "ymin", "xmax", "ymax", "image_name"]

for column in required:
    if column not in df.columns:
        raise RuntimeError(f"Missing column: {column}")

saved = 0

for image_name, results in df.groupby("image_name"):

    image_path = IMAGE_DIR / image_name

    if not image_path.exists():
        print("Missing image:", image_name)
        continue

    with Image.open(image_path) as source:
        image = source.convert("RGB")

    draw = ImageDraw.Draw(image)

    for _, row in results.iterrows():
        x1 = int(row["xmin"])
        y1 = int(row["ymin"])
        x2 = int(row["xmax"])
        y2 = int(row["ymax"])

        draw.rectangle(
            [(x1, y1), (x2, y2)],
            outline="red",
            width=3
        )

        score = row.get("score", None)
        if pd.notna(score):
            draw.text(
                (x1, max(0, y1 - 15)),
                f"{float(score):.2f}",
                fill="yellow"
            )

    output_path = OUTPUT_DIR / f"{image_path.stem}_detected.png"
    image.save(output_path)

    saved += 1
    print(f"Saved: {output_path.name} | Trees: {len(results)}")

print("\n========== COMPLETE ==========")
print("Images saved:", saved)
print("Output folder:", OUTPUT_DIR)
