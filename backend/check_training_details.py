
import inspect
from deepforest import main

model = main.deepforest()

print("\n========== PRETRAINED MODEL LOADING ==========")
print(inspect.getsource(model.load_model))

print("\n========== FIND DATASET CLASS ==========")

# Get the training module used internally by load_dataset()
training_module = model.load_dataset.__globals__.get("training")

if training_module is None:
    print("Training module not found.")
else:
    print("Training module:", training_module.__name__)
    print("Module location:", training_module.__file__)

    BoxDataset = getattr(training_module, "BoxDataset", None)

    if BoxDataset is not None:
        print("\n========== BOX DATASET SOURCE ==========")
        print(inspect.getsource(BoxDataset))
    else:
        print("BoxDataset not found in training module.")

print("\n========== CONFIGURATION ==========")
print("Learning rate:", model.config.train.lr)
print("Epochs:", model.config.train.epochs)
print("Batch size:", model.config.batch_size)
print("Workers:", model.config.workers)

print("\n========== INSPECTION COMPLETE ==========")
