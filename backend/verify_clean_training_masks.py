
from pathlib import Path
import pandas as pd
import cv2

# ==========================================
# PROJECT PATHS
# ==========================================

PROJECT = Path(r"E:\Sejal\panvel-tree-system")

RGB_DIR = Path(
    r"E:\Sejal\NeonTreeEvaluation-master\evaluation\RGB"
)

TRAIN_CSV = PROJECT / "data/neon/training_csv/train_clean.csv"

MANIFEST_CSV = PROJECT / "datasets/neon_yolo_seg/mask_manifest.csv"

REPORT_PATH = PROJECT / "results/clean_training_mask_audit.csv"


# ==========================================
# LOAD DATA
# ==========================================

print("Loading clean training annotations...")

train_df = pd.read_csv(TRAIN_CSV)
manifest_df = pd.read_csv(MANIFEST_CSV)

# Use only training masks
train_manifest = manifest_df[
    manifest_df["split"].astype(str).str.lower() == "train"
].copy()

# Match image names with annotation CSV
train_df["image"] = train_df["image_path"].apply(
    lambda x: Path(str(x)).name
)

# Reconstruct mask IDs using original annotation order
train_df["mask_id"] = (
    train_df.groupby("image", sort=False).cumcount()
)

print("Training images:", train_df["image"].nunique())
print("Training annotations:", len(train_df))
print("Training manifest records:", len(train_manifest))


# ==========================================
# CHECK DUPLICATE MANIFEST ENTRIES
# ==========================================

duplicate_count = train_manifest.duplicated(
    subset=["image", "mask_id"]
).sum()

print("Duplicate manifest keys:", duplicate_count)

# Create lookup
manifest_lookup = {}

for _, row in train_manifest.iterrows():
    key = (row["image"], int(row["mask_id"]))
    manifest_lookup[key] = row


# ==========================================
# AUDIT EACH MASK
# ==========================================

results = []

print("\nChecking masks...")

for _, row in train_df.iterrows():

    image_name = row["image"]
    mask_id = int(row["mask_id"])

    result = {
        "image": image_name,
        "mask_id": mask_id,
        "image_path": str(RGB_DIR / image_name),
        "mask_path": "",
        "original_dimensions": "",
        "mask_dimensions": "",
        "status": ""
    }

    key = (image_name, mask_id)

    # Check manifest entry
    if key not in manifest_lookup:
        result["status"] = "MISSING_MANIFEST_ENTRY"
        results.append(result)
        continue

    mask_record = manifest_lookup[key]
    mask_path = Path(str(mask_record["mask_path"]))

    result["mask_path"] = str(mask_path)

    # Check original image
    image_path = RGB_DIR / image_name

    if not image_path.exists():
        result["status"] = "IMAGE_MISSING"
        results.append(result)
        continue

    original = cv2.imread(str(image_path), cv2.IMREAD_COLOR)

    if original is None:
        result["status"] = "IMAGE_UNREADABLE"
        results.append(result)
        continue

    original_shape = original.shape[:2]

    result["original_dimensions"] = str(original_shape)

    # Check mask file
    if not mask_path.exists():
        result["status"] = "MASK_MISSING"
        results.append(result)
        continue

    mask = cv2.imread(str(mask_path), cv2.IMREAD_GRAYSCALE)

    if mask is None:
        result["status"] = "MASK_UNREADABLE"
        results.append(result)
        continue

    mask_shape = mask.shape[:2]

    result["mask_dimensions"] = str(mask_shape)

    # Compare mask dimensions with original image
    if mask_shape != original_shape:
        result["status"] = "WRONG_DIMENSIONS"

    elif cv2.countNonZero(mask) == 0:
        result["status"] = "EMPTY_MASK"

    else:
        result["status"] = "OK"

    results.append(result)


# ==========================================
# SAVE AUDIT REPORT
# ==========================================

audit_df = pd.DataFrame(results)

REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)

audit_df.to_csv(REPORT_PATH, index=False)


# ==========================================
# PRINT SUMMARY
# ==========================================

print("\n========== CLEAN TRAINING MASK AUDIT ==========")

print("Training images:", train_df["image"].nunique())
print("Training annotations:", len(train_df))
print("Training manifest records:", len(train_manifest))
print("Duplicate manifest keys:", duplicate_count)

print("\nMask status:")

print(
    audit_df["status"].value_counts().to_string()
)

valid_count = (audit_df["status"] == "OK").sum()
problem_count = (audit_df["status"] != "OK").sum()

print("\nTotal valid masks:", valid_count)
print("Total problems:", problem_count)

print("\nAudit report saved to:")
print(REPORT_PATH)

# Display problem details
if problem_count > 0:

    print("\n========== PROBLEM MASKS ==========")

    problems = audit_df[audit_df["status"] != "OK"]

    print(
        problems[
            ["image", "mask_id", "original_dimensions",
             "mask_dimensions", "status"]
        ].to_string(index=False)
    )

else:
    print("\nSUCCESS: All training masks passed the audit!")
