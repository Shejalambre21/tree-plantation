
from pathlib import Path
from deepforest import main

# Project paths
PROJECT_DIR = Path(__file__).resolve().parent.parent

RGB_DIR = Path(
    r"E:\Sejal\NeonTreeEvaluation-master\evaluation\RGB"
)

TRAIN_CSV = PROJECT_DIR / "data" / "neon" / "training_csv" / "train.csv"
VAL_CSV = PROJECT_DIR / "data" / "neon" / "training_csv" / "validation.csv"

MODEL_DIR = PROJECT_DIR / "models"
MODEL_DIR.mkdir(parents=True, exist_ok=True)

CHECKPOINT_PATH = MODEL_DIR / "deepforest_neon_finetuned_3epochs.ckpt"

# Verify paths
print("\n========== CHECKING DATASET PATHS ==========")

for path in [RGB_DIR, TRAIN_CSV, VAL_CSV]:
    print(path, "->", path.exists())
    if not path.exists():
        raise FileNotFoundError(f"Required path not found: {path}")

print("\n========== LOADING PRETRAINED MODEL ==========")

model = main.deepforest()

model.load_model(
    model_name="weecology/deepforest-tree",
    revision="main"
)

print("Pretrained tree detection model loaded.")

# Configure training data
model.config.train.csv_file = str(TRAIN_CSV)
model.config.train.root_dir = str(RGB_DIR)

# Configure validation data
model.config.validation.csv_file = str(VAL_CSV)
model.config.validation.root_dir = str(RGB_DIR)

# CPU settings
model.config.accelerator = "cpu"
model.config.devices = 1
model.config.workers = 0
model.config.batch_size = 1

# Fine-tuning settings
model.config.train.epochs = 3
model.config.train.lr = 0.00005
model.config.train.preload_images = False
model.config.validation.preload_images = False

print("\n========== TRAINING CONFIGURATION ==========")
print("Training images: 136")
print("Validation images: 29")
print("Epochs:", model.config.train.epochs)
print("Learning rate:", model.config.train.lr)
print("Batch size:", model.config.batch_size)
print("Device: CPU")

print("\n========== STARTING FINE-TUNING ==========")

model.create_trainer()

if model.trainer is None:
    raise RuntimeError("DeepForest Trainer was not initialized.")

print("Trainer initialized successfully.")

model.trainer.fit(model)

print("\n========== SAVING FINE-TUNED MODEL ==========")

model.save_model(str(CHECKPOINT_PATH))

print("\nModel saved successfully:")
print(CHECKPOINT_PATH)

print("\n========== TRAINING COMPLETED ==========")
