
from pathlib import Path
import pandas as pd
import numpy as np
import cv2
from PIL import Image
from deepforest import main

# ------------------------------------------------
# 1. PATHS AND SETTINGS
# ------------------------------------------------

CSV_PATH = Path("data/neon/neon_annotations.csv")

RGB_DIR = Path(
    r"E:\Sejal\NeonTreeEvaluation-master\evaluation\RGB"
)

OUTPUT_DIR = Path("data/neon/batch_test_10")
VISUAL_DIR = OUTPUT_DIR / "visualizations"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
VISUAL_DIR.mkdir(parents=True, exist_ok=True)

NUMBER_OF_IMAGES = 10

# ------------------------------------------------
# 2. READ ANNOTATION CSV
# ------------------------------------------------

annotations = pd.read_csv(CSV_PATH)

if "image_path" not in annotations.columns:
    raise ValueError("image_path column not found in CSV.")

# Get unique image paths
image_paths = annotations["image_path"].dropna().drop_duplicates()

# Resolve image paths
valid_images = []

for value in image_paths:

    path = Path(str(value))

    if not path.exists():
        path = RGB_DIR / path.name

    if path.exists() and path.suffix.lower() in [".tif", ".tiff"]:
        valid_images.append(path)

# Skip the image already tested
valid_images = [
    p for p in valid_images
    if p.name != "2018_SJER_3_252000_4104000_image_628.tif"
]

# Select first 10 images
selected_images = valid_images[:NUMBER_OF_IMAGES]

if not selected_images:
    raise ValueError("No valid RGB images found.")

print("\nTotal unique valid images:", len(valid_images))
print("Images selected for testing:", len(selected_images))

# ------------------------------------------------
# 3. LOAD PRETRAINED DEEPFOREST MODEL
# ------------------------------------------------

print("\nLoading pretrained DeepForest model...")

model = main.deepforest()

model.load_model(
    model_name="weecology/deepforest-tree",
    revision="main"
)

print("Model loaded successfully!")

# ------------------------------------------------
# 4. PROCESS EACH IMAGE
# ------------------------------------------------

all_predictions = []
summary = []

for index, image_path in enumerate(selected_images, start=1):

    print("\n-----------------------------------")
    print(f"Processing image {index}/{len(selected_images)}")
    print("Image:", image_path.name)

    try:
        predictions = model.predict_image(
            path=str(image_path)
        )

        if predictions is None or predictions.empty:
            print("No trees detected.")
            predictions = pd.DataFrame(
                columns=[
                    "xmin", "ymin", "xmax",
                    "ymax", "label", "score"
                ]
            )
        else:
            print("Trees detected:", len(predictions))

        # Save image name with predictions
        if not predictions.empty:
            predictions = predictions.copy()
            predictions["source_image"] = image_path.name
            all_predictions.append(predictions)

        summary.append({
            "image": image_path.name,
            "trees_detected": len(predictions),
            "status": "Success"
        })

        # ----------------------------------------
        # 5. CREATE VISUALIZATION
        # ----------------------------------------

        image = np.array(Image.open(image_path).convert("RGB"))

        if image.dtype != np.uint8:
            image = image.astype(np.float32)
            low = np.percentile(image, 1)
            high = np.percentile(image, 99)

            if high > low:
                image = np.clip(
                    (image - low) * 255 / (high - low),
                    0, 255
                ).astype(np.uint8)
            else:
                image = np.zeros(image.shape, dtype=np.uint8)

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

        output_name = image_path.stem + "_prediction.png"

        Image.fromarray(image).save(
            VISUAL_DIR / output_name
        )

        print("Visualization saved:", output_name)

    except Exception as error:

        print("Error processing image:", error)

        summary.append({
            "image": image_path.name,
            "trees_detected": 0,
            "status": f"Failed: {error}"
        })

# ------------------------------------------------
# 6. SAVE COMBINED RESULTS
# ------------------------------------------------

if all_predictions:
    combined = pd.concat(
        all_predictions,
        ignore_index=True
    )
else:
    combined = pd.DataFrame()

combined.to_csv(
    OUTPUT_DIR / "all_predictions.csv",
    index=False
)

summary_df = pd.DataFrame(summary)

summary_df.to_csv(
    OUTPUT_DIR / "detection_summary.csv",
    index=False
)

print("\n===================================")
print("BATCH TEST COMPLETED")
print("===================================")

print("Images processed:", len(summary_df))
print(
    "Total trees detected:",
    summary_df["trees_detected"].sum()
)

print("\nDetection summary:")
print(summary_df.to_string(index=False))

print("\nResults saved in:", OUTPUT_DIR)
