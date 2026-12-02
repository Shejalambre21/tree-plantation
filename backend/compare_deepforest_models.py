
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

CHECKPOINT_1 = (
    PROJECT_DIR / "models" /
    "deepforest_neon_finetuned.ckpt"
)

CHECKPOINT_3 = (
    PROJECT_DIR / "models" /
    "deepforest_neon_finetuned_3epochs.ckpt"
)


def evaluate_model(model, model_name):

    print(f"\n========== {model_name} ==========")

    results = model.__evaluate__(
        csv_file=str(VAL_CSV),
        root_dir=str(RGB_DIR),
        iou_threshold=0.5
    )

    for metric, value in results.items():
        print(f"{metric}: {value}")

    return results


def load_finetuned_model(checkpoint_path):

    if not checkpoint_path.exists():
        raise FileNotFoundError(
            f"Checkpoint not found: {checkpoint_path}"
        )

    checkpoint = torch.load(
        checkpoint_path,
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

    return model


# Check required files
for path in [RGB_DIR, VAL_CSV, CHECKPOINT_1, CHECKPOINT_3]:
    print(path, "->", path.exists())
    if not path.exists():
        raise FileNotFoundError(path)


# 1. Original pretrained model
print("\nLoading original pretrained model...")

original_model = main.deepforest()
original_model.load_model(
    model_name="weecology/deepforest-tree",
    revision="main"
)

original_results = evaluate_model(
    original_model,
    "ORIGINAL PRETRAINED MODEL"
)


# 2. One-epoch fine-tuned model
print("\nLoading 1-epoch fine-tuned model...")

model_1epoch = load_finetuned_model(CHECKPOINT_1)

results_1epoch = evaluate_model(
    model_1epoch,
    "1-EPOCH FINE-TUNED MODEL"
)


# 3. Three-epoch fine-tuned model
print("\nLoading 3-epoch fine-tuned model...")

model_3epochs = load_finetuned_model(CHECKPOINT_3)

results_3epochs = evaluate_model(
    model_3epochs,
    "3-EPOCH FINE-TUNED MODEL"
)


# 4. Compare results
print("\n========== FINAL VALIDATION COMPARISON ==========")

models = {
    "Original": original_results,
    "1 Epoch": results_1epoch,
    "3 Epochs": results_3epochs
}

metrics = sorted(set().union(
    *(result.keys() for result in models.values())
))

for metric in metrics:
    print(f"\n{metric}")

    for name, result in models.items():
        print(f"{name}: {result.get(metric)}")


print("\n========== VALIDATION COMPLETED ==========")
