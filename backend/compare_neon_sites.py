
from pathlib import Path
import pandas as pd

PROJECT_DIR = Path(__file__).resolve().parent.parent

TRAIN = PROJECT_DIR / "data/neon/training_csv/train.csv"
VAL = PROJECT_DIR / "data/neon/training_csv/validation.csv"

train = pd.read_csv(TRAIN)
val = pd.read_csv(VAL)

def get_site(filename):
    name = Path(str(filename).strip()).stem

    if name.startswith("2018_") or name.startswith("2019_"):
        parts = name.split("_")
        return parts[1] if len(parts) > 1 else "UNKNOWN"

    return name.split("_")[0]


# Keep only unique images before counting sites
train_images = train[["image_path"]].drop_duplicates().copy()
val_images = val[["image_path"]].drop_duplicates().copy()

train_images["site"] = train_images["image_path"].apply(get_site)
val_images["site"] = val_images["image_path"].apply(get_site)

train_sites = train_images["site"].value_counts()
val_sites = val_images["site"].value_counts()

all_sites = sorted(set(train_sites.index) | set(val_sites.index))

result = pd.DataFrame([
    {
        "site": site,
        "train_images": int(train_sites.get(site, 0)),
        "validation_images": int(val_sites.get(site, 0))
    }
    for site in all_sites
])

print("\n========== NEON SITE DISTRIBUTION ==========")
print(result.to_string(index=False))

print("\nTotal training images:", len(train_images))
print("Total validation images:", len(val_images))
print("Unique training sites:", len(train_sites))
print("Unique validation sites:", len(val_sites))

output = PROJECT_DIR / "results/validation_error_analysis/site_distribution.csv"
output.parent.mkdir(parents=True, exist_ok=True)
result.to_csv(output, index=False)

print("\nSaved:", output)
