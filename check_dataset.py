
from pathlib import Path
import sys

print("CHECK DATASET SCRIPT STARTED", flush=True)
print("Python:", sys.executable, flush=True)
print("Current folder:", Path.cwd(), flush=True)

ROOT = Path(r"E:\Sejal\NeonTreeEvaluation-master")

print("\nChecking dataset folder:", ROOT, flush=True)
print("Folder exists:", ROOT.exists(), flush=True)

if not ROOT.exists():
    print("\nERROR: Dataset folder not found!", flush=True)
    print("Folders in project directory:", flush=True)

    project = Path(r"E:\Sejal\panvel-tree-system")

    for item in project.iterdir():
        print(item.name, flush=True)

    sys.exit(1)

print("\nDataset folder contents:", flush=True)

for item in ROOT.iterdir():
    print(
        item.name,
        "DIR" if item.is_dir() else "FILE",
        flush=True
    )

# Find images recursively
extensions = [
    "*.jpg", "*.jpeg", "*.png", "*.tif", "*.tiff"
]

images = []

for ext in extensions:
    images.extend(ROOT.rglob(ext))

# Find XML annotations recursively
xml_files = list(ROOT.rglob("*.xml"))

print("\nTotal images:", len(images), flush=True)
print("Total XML annotations:", len(xml_files), flush=True)

print("\nFirst 10 images:", flush=True)

for image in images[:10]:
    print(image, flush=True)

print("\nFirst 10 XML files:", flush=True)

for xml in xml_files[:10]:
    print(xml, flush=True)

print("\nDATASET CHECK COMPLETED", flush=True)

