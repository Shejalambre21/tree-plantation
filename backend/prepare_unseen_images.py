
from pathlib import Path
import pandas as pd
import shutil

PROJECT_DIR = Path(r"E:\Sejal\panvel-tree-system")
RGB_DIR = Path(r"E:\Sejal\NeonTreeEvaluation-master\evaluation\RGB")

OUTPUT_DIR = PROJECT_DIR / "data" / "unseen_images" / "neon"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# Read all images already used in the dataset splits
split_files = [
    PROJECT_DIR / "data" / "neon" / "training_csv" / "train.csv",
    PROJECT_DIR / "data" / "neon" / "training_csv" / "validation.csv",
    PROJECT_DIR / "data" / "neon" / "training_csv" / "test.csv",
]

used_images = set()

for csv_file in split_files:
    df = pd.read_csv(csv_file)
    used_images.update(df["image_path"].dropna().astype(str).str.lower())

# Get available NEON RGB images
all_images = sorted(RGB_DIR.glob("*.tif"))

# Select images not used in any split
unseen_images = [
    image for image in all_images
    if image.name.lower() not in used_images
]

# Copy up to 20 images for the first test
selected_images = unseen_images[:20]

for image in selected_images:
    destination = OUTPUT_DIR / image.name

    if not destination.exists():
        shutil.copy2(image, destination)

print("\n========== UNSEEN IMAGE PREPARATION ==========")
print("Total RGB images:", len(all_images))
print("Images used in splits:", len(used_images))
print("Unseen images available:", len(unseen_images))
print("Images copied:", len(selected_images))
print("Output folder:", OUTPUT_DIR)
