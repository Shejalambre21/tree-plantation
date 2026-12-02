
from pathlib import Path
import pandas as pd

# Image directory
RGB_DIR = Path(
    r"E:\Sejal\NeonTreeEvaluation-master\evaluation\RGB"
)

# Original split directory
SOURCE_DIR = Path("data/neon/splits")

# New compatible CSV directory
OUTPUT_DIR = Path("data/neon/training_csv")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

for split in ["train", "validation", "test"]:

    source_file = SOURCE_DIR / f"{split}.csv"
    output_file = OUTPUT_DIR / f"{split}.csv"

    df = pd.read_csv(source_file)

    # Convert absolute image paths to filenames
    df["image_path"] = df["image_path"].apply(
        lambda p: Path(p).name
    )

    # Check that every image exists
    missing = [
        name for name in df["image_path"].unique()
        if not (RGB_DIR / name).is_file()
    ]

    if missing:
        print(f"\nERROR: Missing images in {split}:")
        print(missing[:10])
        raise SystemExit(1)

    # Check that filenames uniquely identify images
    original = pd.read_csv(source_file)
    mapping = original[["image_path"]].copy()
    mapping["filename"] = mapping["image_path"].apply(
        lambda p: Path(p).name
    )

    if mapping.groupby("filename")["image_path"].nunique().max() > 1:
        raise ValueError(
            f"Duplicate filenames refer to different images in {split}"
        )

    df.to_csv(output_file, index=False)

    print(f"\n{split.upper()} CSV created")
    print("Rows:", len(df))
    print("Unique images:", df["image_path"].nunique())
    print("Missing images:", len(missing))
    print("Saved:", output_file)

print("\nALL TRAINING CSV FILES PREPARED SUCCESSFULLY")
