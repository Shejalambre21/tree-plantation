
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

LATEST_CHECKPOINT = (
    PROJECT_DIR / "models" /
    "deepforest_neon_experiment_v2_3epochs.ckpt"
)


def load_latest_model():
    print("\nLoading latest fine-tuned checkpoint...")

    checkpoint = torch.load(
        LATEST_CHECKPOINT,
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


def evaluate_model(model, name):
    print(f"\n========== {name} ==========")

    results = model.__evaluate__(
        csv_file=str(VAL_CSV),
        root_dir=str(RGB_DIR),
        iou_threshold=0.5
    )

    print("Box precision:", results.get("box_precision"))
    print("Box recall:", results.get("box_recall"))

    predictions = results.get("predictions")
    ground_truth = results.get("ground_df")

    print(
        "Predictions:",
        len(predictions) if predictions is not None else "N/A"
    )

    print(
        "Ground truth boxes:",
        len(ground_truth) if ground_truth is not None else "N/A"
    )

    return results


# Verify paths
for path in [RGB_DIR, VAL_CSV, LATEST_CHECKPOINT]:
    print(path, "->", path.exists())

    if not path.exists():
        raise FileNotFoundError(path)


# 1. Evaluate original pretrained model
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


# 2. Evaluate latest checkpoint
latest_model = load_latest_model()

latest_results = evaluate_model(
    latest_model,
    "LATEST EXPERIMENT V2 - 3 EPOCHS"
)


# 3. Final comparison
print("\n========== FINAL VALIDATION COMPARISON ==========")

print(
    f"Original precision: "
    f"{original_results['box_precision']:.4f}"
)

print(
    f"Latest precision: "
    f"{latest_results['box_precision']:.4f}"
)

print(
    f"Original recall: "
    f"{original_results['box_recall']:.4f}"
)

print(
    f"Latest recall: "
    f"{latest_results['box_recall']:.4f}"
)

print("\n========== EVALUATION COMPLETED ==========")
