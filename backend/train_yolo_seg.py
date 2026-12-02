
from pathlib import Path
from ultralytics import YOLO

PROJECT = Path(r"E:\Sejal\panvel-tree-system")
DATA_YAML = PROJECT / "datasets" / "neon_yolo_seg_final" / "data.yaml"
WEIGHTS = "yolo11s-seg.pt"

print("Loading pre-trained YOLO11s-seg model...")
model = YOLO(WEIGHTS)

print("Starting fine-tuning on NEON tree dataset...")

results = model.train(
    data=str(DATA_YAML),
    epochs=50,
    patience=15,
    imgsz=416,
    batch=2,
    device="cpu",
    workers=0,
    cache=False,
    amp=False,
    save=True,
    plots=True,
    val=True,
    seed=42,
    deterministic=True,
    project=str(PROJECT / "runs" / "tree_seg"),
    name="yolo11s_seg_neon_v1",
    exist_ok=False,
    verbose=True
)

print("\n========== TRAINING FINISHED ==========")
print("Training results:", results.save_dir)
print("Best model:", Path(results.save_dir) / "weights" / "best.pt")
print("Last model:", Path(results.save_dir) / "weights" / "last.pt")
