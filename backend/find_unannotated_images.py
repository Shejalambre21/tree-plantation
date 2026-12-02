
from pathlib import Path
import pandas as pd

RGB_DIR = Path(r"E:\Sejal\NeonTreeEvaluation-master\evaluation\RGB")
PROJECT_DIR = Path(r"E:\Sejal\panvel-tree-system")

csv_files = [
    PROJECT_DIR / "data/neon/training_csv/train.csv",
    PROJECT_DIR / "data/neon/training_csv/validation.csv",
    PROJECT_DIR / "data/neon/training_csv/test.csv",
]

# Get all images that already have annotations
annotated = set()

for csv_file in csv_files:
    df = pd.read_csv(csv_file)
    annotated.update(
        Path(str(p)).name for p in df["image_path"].dropna()
    )

# Find images without annotations
all_images = sorted(
    p for p in RGB_DIR.iterdir()
    if p.suffix.lower() in [".tif", ".tiff", ".jpg", ".jpeg", ".png"]
)

unannotated = [
    p for p in all_images
    if p.name not in annotated
]

print("Total RGB images:", len(all_images))
print("Images with annotations:", len(annotated))
print("Images without annotations:", len(unannotated))

print("\nFirst 10 unannotated images:")

for p in unannotated[:10]:
    print(p.name)

# Save complete list
output = PROJECT_DIR / "results" / "unannotated_images.txt"
output.parent.mkdir(parents=True, exist_ok=True)
output.write_text(
    "\n".join(str(p) for p in unannotated),
    encoding="utf-8"
)

print("\nComplete list saved to:", output)
