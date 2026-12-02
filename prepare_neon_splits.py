
from pathlib import Path
import random
import pandas as pd

# -----------------------------------------
# 1. PATHS
# -----------------------------------------

CSV_PATH = Path("data/neon/neon_annotations.csv")
OUTPUT_DIR = Path("data/neon/splits")

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# -----------------------------------------
# 2. LOAD ANNOTATIONS
# -----------------------------------------

df = pd.read_csv(CSV_PATH)

required_columns = [
    "image_path", "xmin", "ymin",
    "xmax", "ymax", "label"
]

for col in required_columns:
    if col not in df.columns:
        raise ValueError(f"Missing column: {col}")

# Check coordinates
coordinate_columns = ["xmin", "ymin", "xmax", "ymax"]

for col in coordinate_columns:
    df[col] = pd.to_numeric(df[col], errors="coerce")

if df[required_columns].isnull().any().any():
    raise ValueError("Missing or invalid annotation values found.")

invalid = (
    (df["xmax"] <= df["xmin"]) |
    (df["ymax"] <= df["ymin"])
)

if invalid.any():
    raise ValueError(
        f"{invalid.sum()} invalid bounding boxes found. "
        "Check annotations before splitting."
    )

# -----------------------------------------
# 3. CHECK IMAGE FILES
# -----------------------------------------

image_paths = df["image_path"].drop_duplicates().tolist()

missing = [
    path for path in image_paths
    if not Path(path).exists()
]

if missing:
    raise FileNotFoundError(
        f"{len(missing)} image files are missing."
    )

# -----------------------------------------
# 4. SPLIT BY UNIQUE IMAGE
# -----------------------------------------

random.seed(42)

random.shuffle(image_paths)

total = len(image_paths)

train_count = round(total * 0.70)
val_count = round(total * 0.15)
test_count = total - train_count - val_count

train_images = set(image_paths[:train_count])
val_images = set(
    image_paths[train_count:train_count + val_count]
)
test_images = set(
    image_paths[train_count + val_count:]
)

# -----------------------------------------
# 5. CREATE CSV FILES
# -----------------------------------------

train_df = df[df["image_path"].isin(train_images)].copy()
val_df = df[df["image_path"].isin(val_images)].copy()
test_df = df[df["image_path"].isin(test_images)].copy()

train_df.to_csv(OUTPUT_DIR / "train.csv", index=False)
val_df.to_csv(OUTPUT_DIR / "validation.csv", index=False)
test_df.to_csv(OUTPUT_DIR / "test.csv", index=False)

# Save image-level manifest
manifest = []

for split_name, paths in [
    ("train", train_images),
    ("validation", val_images),
    ("test", test_images)
]:
    for path in sorted(paths):
        manifest.append({
            "image_path": path,
            "split": split_name
        })

pd.DataFrame(manifest).to_csv(
    OUTPUT_DIR / "split_manifest.csv",
    index=False
)

# -----------------------------------------
# 6. VERIFY SPLITS
# -----------------------------------------

assert train_images.isdisjoint(val_images)
assert train_images.isdisjoint(test_images)
assert val_images.isdisjoint(test_images)

assert len(train_df) + len(val_df) + len(test_df) == len(df)

print("\n========== DATASET SPLIT COMPLETED ==========")

print("\nImage counts:")
print("Training:", len(train_images))
print("Validation:", len(val_images))
print("Testing:", len(test_images))

print("\nAnnotation box counts:")
print("Training:", len(train_df))
print("Validation:", len(val_df))
print("Testing:", len(test_df))

print("\nTotal images:", total)
print("Total annotation boxes:", len(df))

print("\nAll images are separated correctly.")
print("No image overlap between splits.")

print("\nFiles saved in:", OUTPUT_DIR)
