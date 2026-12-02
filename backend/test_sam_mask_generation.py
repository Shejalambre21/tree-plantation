from pathlib import Path
import pandas as pd
import numpy as np
import cv2
from ultralytics import SAM

PROJECT = Path(__file__).resolve().parent.parent
RGB_DIR = Path(r"E:\Sejal\NeonTreeEvaluation-master\evaluation\RGB")
CSV_PATH = PROJECT / "data" / "neon" / "training_csv" / "train.csv"
OUT_DIR = PROJECT / "results" / "sam_sample"
OUT_DIR.mkdir(parents=True, exist_ok=True)

df = pd.read_csv(CSV_PATH)

# Select an image containing 5 to 15 annotated trees
counts = df.groupby("image_path").size()
candidates = counts[(counts >= 5) & (counts <= 15)]

if candidates.empty:
    raise RuntimeError("No suitable sample image found.")

image_name = candidates.index[0]
image_path = RGB_DIR / image_name

rows = df[df["image_path"] == image_name]
boxes = rows[["xmin", "ymin", "xmax", "ymax"]].to_numpy(dtype=np.float32)

print("Sample image:", image_name)
print("Image dimensions:", cv2.imread(str(image_path)).shape[:2])
print("Input tree boxes:", len(boxes))

print("\nLoading SAM 2.1 Tiny...")
sam = SAM("sam2.1_t.pt")

print("Generating tree masks...")
results = sam(str(image_path), bboxes=boxes)

result = results[0]

if result.masks is None:
    print("No masks generated.")
else:
    masks = result.masks.data.cpu().numpy()
    print("Generated masks:", len(masks))
    print("Mask dimensions:", masks.shape)

    preview = result.plot()
    output_path = OUT_DIR / "sam_sample_preview.jpg"
    cv2.imwrite(str(output_path), preview)

    print("Preview saved:", output_path)

print("\nSample test finished.")
