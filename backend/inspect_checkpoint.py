
from pathlib import Path
import torch
import inspect
from deepforest import main

PROJECT_DIR = Path(__file__).resolve().parent.parent

CHECKPOINT = PROJECT_DIR / "models" / "deepforest_neon_finetuned.ckpt"

print("\n========== CHECKPOINT CHECK ==========")

print("Checkpoint exists:", CHECKPOINT.exists())

if not CHECKPOINT.exists():
    raise FileNotFoundError(CHECKPOINT)

checkpoint = torch.load(
    CHECKPOINT,
    map_location="cpu",
    weights_only=False
)

print("\nCheckpoint keys:")
print(list(checkpoint.keys()))

print("\nState dictionary sample:")
state_dict = checkpoint.get("state_dict", {})

for key in list(state_dict.keys())[:15]:
    print(key)

print("\nTotal saved parameters:", len(state_dict))

print("\n========== DEEPFOREST EVALUATION API ==========")

model = main.deepforest()

print("\nEvaluation method signature:")
print(inspect.signature(model.__evaluate__))

print("\nEvaluation method source:")
print(inspect.getsource(model.__evaluate__))

print("\n========== INSPECTION COMPLETED ==========")
