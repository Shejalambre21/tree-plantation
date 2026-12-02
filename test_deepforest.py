
from pathlib import Path
import pandas as pd
import cv2
import numpy as np
from PIL import Image
from deepforest import main

# File paths
CSV_PATH = Path("data/neon/neon_annotations.csv")
OUTPUT_DIR = Path("data/neon/pretrained_test")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# Read annotation CSV
annotations = pd.read_csv(CSV_PATH)

if annotations.empty:
    raise ValueError("Annotation CSV is empty.")

image_path = Path(annotations.iloc[0]["image_path"])

print("Testing image:", image_path)

if not image_path.exists():
    raise FileNotFoundError(f"Image not found: {image_path}")

# Load pretrained DeepForest
print("\nLoading pretrained DeepForest model...")

model = main.deepforest()
model.load_model(
    model_name="weecology/deepforest-tree",
    revision="main"
)

print("Model loaded successfully!")

# Detect trees
print("\nDetecting trees...")

predictions = model.predict_image(
    path=str(image_path)
)

# Check predictions
if predictions is None or predictions.empty:
    print("No trees detected.")
    predictions = pd.DataFrame(
        columns=["xmin", "ymin", "xmax", "ymax", "score", "label"]
    )
else:
    print("Trees detected:", len(predictions))
    print(predictions.head())

# Save prediction CSV
csv_output = OUTPUT_DIR / "predictions.csv"
predictions.to_csv(csv_output, index=False)

print("\nPrediction CSV saved:", csv_output)


# Generate visualization using OpenCV
print("\nGenerating visualization...")

# Read original TIFF image
image = np.array(Image.open(image_path))

# Handle image channels
if image.ndim == 2:
    image = cv2.cvtColor(image, cv2.COLOR_GRAY2RGB)

if image.shape[-1] == 4:
    image = image[:, :, :3]

# Convert image to 8-bit if required
if image.dtype != np.uint8:
    image = image.astype(np.float32)
    low = np.percentile(image, 1)
    high = np.percentile(image, 99)

    if high > low:
        image = np.clip(
            (image - low) * 255 / (high - low), 0, 255
        ).astype(np.uint8)
    else:
        image = np.zeros(image.shape, dtype=np.uint8)

# Draw bounding boxes around detected trees
for _, row in predictions.iterrows():

    x1 = int(max(0, row["xmin"]))
    y1 = int(max(0, row["ymin"]))
    x2 = int(min(image.shape[1] - 1, row["xmax"]))
    y2 = int(min(image.shape[0] - 1, row["ymax"]))

    score = float(row["score"])

    cv2.rectangle(
        image,
        (x1, y1),
        (x2, y2),
        (0, 255, 0),
        2
    )

    cv2.putText(
        image,
        f"Tree {score:.2f}",
        (x1, max(15, y1 - 5)),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.4,
        (255, 0, 0),
        1
    )

# Save visualization
image_output = OUTPUT_DIR / "prediction_visualization.png"

Image.fromarray(image).save(image_output)

print("Visualization saved:", image_output)
print("\nPRETRAINED MODEL TEST COMPLETED")
