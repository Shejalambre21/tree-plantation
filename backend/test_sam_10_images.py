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

OUT_DIR = PROJECT / "results" / "sam_10_image_test"
OUT_DIR.mkdir(parents=True, exist_ok=True)

df = pd.read_csv(CSV_PATH)

# Count annotated trees per image
counts = df.groupby("image_path").size()

# Select 10 different images with varied tree counts
targets = [3, 5, 7, 9, 11, 13, 15, 18, 22, 25]

selected = []
available = counts.copy()

for target in targets:
    available = available.drop(
        labels=selected, errors="ignore"
    )

    if available.empty:
        break

    name = (available - target).abs().idxmin()
    selected.append(name)

print("Selected images:", len(selected))

for name in selected:
    print(name, "| Tree boxes:", int(counts[name]))

print("\nLoading SAM 2.1 Tiny...")
sam = SAM("sam2.1_t.pt")

summary = []

for index, name in enumerate(selected, start=1):

    print(f"\n========== IMAGE {index}/{len(selected)} ==========")

    image_path = RGB_DIR / name

    if not image_path.exists():
        print("Image not found:", image_path)
        continue

    rows = df[df["image_path"] == name]

    boxes = rows[
        ["xmin", "ymin", "xmax", "ymax"]
    ].to_numpy(dtype=np.float32)

    results = sam(str(image_path), bboxes=boxes)
    result = results[0]

    if result.masks is None:
        print("No masks generated")
        continue

    masks = result.masks.data.cpu().numpy()

    preview = result.plot()

    output_path = OUT_DIR / f"image_{index:02d}_preview.jpg"

    cv2.imwrite(str(output_path), preview)

    print("Input tree boxes:", len(boxes))
    print("Generated masks:", len(masks))
    print("Preview saved:", output_path)

    summary.append({
        "image": name,
        "input_boxes": len(boxes),
        "generated_masks": len(masks),
        "preview": str(output_path)
    })

pd.DataFrame(summary).to_csv(
    OUT_DIR / "summary.csv", index=False
)

print("\n========== TEST COMPLETED ==========")
print("Images processed:", len(summary))
print("Output folder:", OUT_DIR)
