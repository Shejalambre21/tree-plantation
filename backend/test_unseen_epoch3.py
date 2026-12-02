
from pathlib import Path
import torch
import pandas as pd
from deepforest import main

# Project paths
PROJECT_DIR = Path(r"E:\Sejal\panvel-tree-system")
IMAGE_DIR = PROJECT_DIR / "data" / "unseen_images" / "neon"
CHECKPOINT = PROJECT_DIR / "models" / "deepforest_neon_finetuned_3epochs.ckpt"

OUTPUT_DIR = PROJECT_DIR / "results" / "unseen_epoch3"
ANNOTATED_DIR = OUTPUT_DIR / "annotated_images"

ANNOTATED_DIR.mkdir(parents=True, exist_ok=True)

# Check paths
if not CHECKPOINT.exists():
    raise FileNotFoundError(f"Checkpoint not found: {CHECKPOINT}")

if not IMAGE_DIR.exists():
    raise FileNotFoundError(f"Image folder not found: {IMAGE_DIR}")

# Find images
image_files = sorted(
    list(IMAGE_DIR.glob("*.tif")) +
    list(IMAGE_DIR.glob("*.tiff")) +
    list(IMAGE_DIR.glob("*.jpg")) +
    list(IMAGE_DIR.glob("*.png"))
)

if not image_files:
    raise RuntimeError("No images found in unseen image folder.")

print(f"\nImages found: {len(image_files)}")

# Load the original DeepForest architecture and pretrained weights
print("\nLoading DeepForest model...")
model = main.deepforest()
model.load_model(
    model_name="weecology/deepforest-tree",
    revision="main"
)

# Load our 3-epoch fine-tuned checkpoint
print("\nLoading 3-epoch fine-tuned checkpoint...")
checkpoint = torch.load(
    CHECKPOINT,
    map_location="cpu",
    weights_only=False
)

model.load_state_dict(checkpoint["state_dict"], strict=True)
model.set_labels(checkpoint["label_dict"])

model.model.eval()

# Run predictions
all_predictions = []

for index, image_path in enumerate(image_files, start=1):
    print(f"\n[{index}/{len(image_files)}] Testing: {image_path.name}")

    try:
        predictions = model.predict_image(path=str(image_path))

        if predictions is None or predictions.empty:
            print("No trees detected.")
            continue

        predictions = predictions.copy()
        predictions["image_name"] = image_path.name

        all_predictions.append(predictions)

        # Save annotated image
        output_path = ANNOTATED_DIR / f"{image_path.stem}_detected.png"

        model.predict_image(
            path=str(image_path)
        )

        # Use DeepForest's plot utility to draw boxes
        from deepforest import visualize

        image = visualize.plot_results(
            predictions=predictions,
            image_path=str(image_path),
            savedir=str(ANNOTATED_DIR)
        )

        print(f"Trees detected: {len(predictions)}")

    except Exception as error:
        print(f"Error processing {image_path.name}: {error}")

# Save combined CSV
if all_predictions:
    combined = pd.concat(all_predictions, ignore_index=True)
else:
    combined = pd.DataFrame()

csv_path = OUTPUT_DIR / "epoch3_unseen_predictions.csv"
combined.to_csv(csv_path, index=False)

print("\n========== TEST COMPLETE ==========")
print("Images tested:", len(image_files))
print("Total detected tree boxes:", len(combined))
print("Prediction CSV:", csv_path)
print("Annotated images folder:", ANNOTATED_DIR)
