
import inspect
from deepforest import main

model = main.deepforest()

methods = [
    "load_dataset",
    "create_trainer",
    "training_step",
    "train_dataloader",
    "val_dataloader",
    "save_model"
]

for method_name in methods:
    method = getattr(model, method_name, None)

    print("\n" + "=" * 65)
    print("METHOD:", method_name)

    if method is None:
        print("Not available")
        continue

    try:
        print("SIGNATURE:")
        print(inspect.signature(method))

        print("\nSOURCE:")
        print(inspect.getsource(method)[:5000])

    except Exception as error:
        print("Could not inspect:", error)

print("\nINSPECTION COMPLETED")
