
from pathlib import Path
import pandas as pd

csv_path = Path("data/neon/neon_annotations.csv")

df = pd.read_csv(csv_path)

print("\nCSV columns:")
print(df.columns.tolist())

print("\nTotal annotation boxes:", len(df))

# Get unique image paths
images = df["image_path"].dropna().unique()

print("Unique annotated images:", len(images))

# Check image availability
valid = []
missing = []

for value in images:
    path = Path(str(value))

    if path.exists():
        valid.append(path)
    else:
        missing.append(str(value))

print("Images found:", len(valid))
print("Images missing:", len(missing))

print("\nSample image paths:")
for path in valid[:5]:
    print(path)

print("\nDataset availability check completed.")
