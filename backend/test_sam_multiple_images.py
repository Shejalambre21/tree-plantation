from pathlib import Path
import pandas as pd
import numpy as np
import cv2
from ultralytics import SAM

PROJECT = Path(__file__).resolve().parent.parent
RGB_DIR = Path(r"E:\Sejal\NeonTreeEvaluation-master\evaluation\RGB")
CSV_PATH = PROJECT / "data" / "neon" / "training_csv" / "train.csv"
OUT_DIR = PROJECT / "results" / "sam_multi_test"

OUT_DIR.mkdir(parents=True, exist_ok=True)

df = pd.read_csv(CSV_PATH)

# Select images with different numbers of annotated trees
counts = df.groupby("image_path").size()

targets = [5, 10, 15]
selected = []

for target in targets:
    available = counts[~counts.index.isin(selected)]
    image_name = (available - target).abs().idxmin()
    selected.append(image_name)

print("Selected images:")
for name in selected:
    print(name, "| Trees:", int(counts[name]))

print("\nLoading SAM 2.1 Tiny...")
sam = SAM("sam2.1_t.pt")

for index, image_name in enumerate(selected, start=1):
    print(f"\n========== IMAGE {index}/3 ==========")

    image_path = RGB_DIR / image_name
    rows = df[df["image_path"] == image_name]

    boxes = rows[
        ["xmin", "ymin", "xmax", "ymax"]
    ].to_numpy(dtype=np.float32)

    results = sam(str(image_path), bboxes=boxes)
    result = results[0]

    if result.masks is None:
        print("No masks generated!")
        continue

    masks = result.masks.data.cpu().numpy()

    print("Image:", image_name)
    print("Input boxes:", len(boxes))
    print("Generated masks:", len(masks))

    for mask_id, mask in enumerate(masks):
        area = int((mask > 0).sum())
        print(f"Mask {mask_id}: area = {area} pixels")

    preview = result.plot()

    output_path = OUT_DIR / f"image_{index}_preview.jpg"
    cv2.imwrite(str(output_path), preview)

    print("Saved:", output_path)

print("\nAll 3 image tests completed.")
