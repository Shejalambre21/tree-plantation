
from pathlib import Path
import torch
from deepforest import main

# Project paths
PROJECT_DIR = Path(__file__).resolve().parent.parent

RGB_DIR = Path(
    r"E:\Sejal\NeonTreeEvaluation-master\evaluation\RGB"
)

VAL_CSV = (
    PROJECT_DIR / "data" / "neon" /
    "training_csv" / "validation.csv"
)

CHECKPOINT = (
    PROJECT_DIR / "models" /
    "deepforest_neon_experiment_v2_3epochs.ckpt"
)

OUTPUT_DIR = PROJECT_DIR / "results" / "validation_error_analysis"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


# Check paths
for path in [RGB_DIR, VAL_CSV, CHECKPOINT]:
    print(path, "->", path.exists())
    if not path.exists():
        raise FileNotFoundError(path)


# Load latest fine-tuned model
print("\nLoading latest fine-tuned model...")

checkpoint = torch.load(
    CHECKPOINT,
    map_location="cpu",
    weights_only=False
)

model = main.deepforest()

model.load_model(
    model_name="weecology/deepforest-tree",
    revision="main"
)

model.load_state_dict(
    checkpoint["state_dict"],
    strict=True
)

model.set_labels(checkpoint["label_dict"])


# Evaluate validation images
print("\nEvaluating validation dataset...")

results = model.__evaluate__(
    csv_file=str(VAL_CSV),
    root_dir=str(RGB_DIR),
    iou_threshold=0.5
)

# Extract predictions and ground truth
predictions = results["predictions"]
ground_truth = results["ground_df"]

print("\n========== PREDICTION INFORMATION ==========")
print("Predictions shape:", predictions.shape)
print("Ground truth shape:", ground_truth.shape)

print("\nPrediction columns:")
print(predictions.columns.tolist())

print("\nGround truth columns:")
print(ground_truth.columns.tolist())

print("\nFirst prediction rows:")
print(predictions.head())

print("\nFirst ground-truth rows:")
print(ground_truth.head())


# Save raw results
predictions.to_csv(
    OUTPUT_DIR / "validation_predictions.csv",
    index=False
)

ground_truth.to_csv(
    OUTPUT_DIR / "validation_ground_truth.csv",
    index=False
)

print("\nRaw files saved in:")
print(OUTPUT_DIR)

print("\n========== INSPECTION COMPLETED ==========")
