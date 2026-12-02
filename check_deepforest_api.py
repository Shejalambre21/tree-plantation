import inspect
import deepforest
from deepforest import main

print("DeepForest version:", getattr(deepforest, "__version__", "unknown"))

model = main.deepforest()
print("\nAvailable model methods:")
methods = [m for m in dir(model) if not m.startswith("_") and callable(getattr(model, m))]
print(methods)

for fn_name in ["use_release", "predict_image", "predict_tile", "create_trainer"]:
    if hasattr(model, fn_name):
        sig = inspect.signature(getattr(model, fn_name))
        print(f"\n{fn_name}{sig}")
