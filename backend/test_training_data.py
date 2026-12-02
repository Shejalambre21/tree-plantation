
from pathlib import Path
from deepforest import main

PROJECT_DIR = Path(__file__).resolve().parent.parent

RGB_DIR = Path(r"E:\Sejal\NeonTreeEvaluation-master\evaluation\RGB")
TRAIN_CSV = PROJECT_DIR / "data" / "neon" / "training_csv" / "train.csv"
VAL_CSV = PROJECT_DIR / "data" / "neon" / "training_csv" / "validation.csv"

model = main.deepforest()

print("\n========== TEST TRAINING DATA ==========")

print("\nLoading training dataset...")

train_loader = model.load_dataset(
    csv_file=str(TRAIN_CSV),
    root_dir=str(RGB_DIR),
    batch_size=1,
    shuffle=False
)

print("Training images:", len(train_loader.dataset))

print("\nLoading validation dataset...")

val_loader = model.load_dataset(
    csv_file=str(VAL_CSV),
    root_dir=str(RGB_DIR),
    batch_size=1,
    shuffle=False
)

print("Validation images:", len(val_loader.dataset))

print("\nChecking one training batch...")

images, targets, image_names = next(iter(train_loader))

print("Image name:", image_names[0])
print("Image tensor shape:", images[0].shape)
print("Number of tree boxes:", len(targets[0]["boxes"]))
print("Bounding boxes:")
print(targets[0]["boxes"][:5])

print("\n========== DATA TEST COMPLETED ==========")
