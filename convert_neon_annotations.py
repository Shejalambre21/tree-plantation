
from pathlib import Path
import xml.etree.ElementTree as ET
import pandas as pd

# Dataset paths
ROOT = Path(r"E:\Sejal\NeonTreeEvaluation-master")

RGB_DIR = ROOT / "evaluation" / "RGB"
ANNOTATION_DIR = ROOT / "annotations"

# Output location
OUTPUT_DIR = Path(r"E:\Sejal\panvel-tree-system\data\neon")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

OUTPUT_CSV = OUTPUT_DIR / "neon_annotations.csv"

# Supported RGB image formats
extensions = ["*.tif", "*.tiff", "*.jpg", "*.jpeg", "*.png"]

# Find RGB images
images = []

for ext in extensions:
    images.extend(RGB_DIR.rglob(ext))

# Create image lookup using filename without extension
image_lookup = {
    image.stem.lower(): image
    for image in images
}

rows = []
matched_files = 0
missing_images = []
invalid_boxes = []

# Process XML annotations
for xml_file in sorted(ANNOTATION_DIR.rglob("*.xml")):

    image_path = image_lookup.get(xml_file.stem.lower())

    # Skip XML files without corresponding RGB images
    if image_path is None:
        missing_images.append(xml_file.name)
        continue

    try:
        tree = ET.parse(xml_file)
        root = tree.getroot()

        matched_files += 1

        objects = root.findall("object")

        for obj in objects:

            label = obj.findtext("name", default="Tree")

            box = obj.find("bndbox")

            if box is None:
                invalid_boxes.append(
                    (xml_file.name, "Missing bounding box")
                )
                continue

            try:
                xmin = float(box.findtext("xmin"))
                ymin = float(box.findtext("ymin"))
                xmax = float(box.findtext("xmax"))
                ymax = float(box.findtext("ymax"))

            except (TypeError, ValueError):
                invalid_boxes.append(
                    (xml_file.name, "Invalid coordinates")
                )
                continue

            # Read dimensions from XML
            size = root.find("size")

            if size is not None:
                width = float(size.findtext("width"))
                height = float(size.findtext("height"))

                if (
                    xmin < 0 or ymin < 0
                    or xmax > width or ymax > height
                    or xmax <= xmin or ymax <= ymin
                ):
                    invalid_boxes.append(
                        (xml_file.name, "Coordinates outside image bounds")
                    )
                    continue

            rows.append({
                "image_path": str(image_path.resolve()),
                "xmin": xmin,
                "ymin": ymin,
                "xmax": xmax,
                "ymax": ymax,
                "label": label
            })

    except ET.ParseError as error:
        print("XML parsing error:", xml_file.name, error)

# Save annotations
columns = [
    "image_path",
    "xmin",
    "ymin",
    "xmax",
    "ymax",
    "label"
]

df = pd.DataFrame(rows, columns=columns)
df.to_csv(OUTPUT_CSV, index=False)

# Print report
print("\n" + "=" * 55)
print("NEON ANNOTATION CONVERSION REPORT")
print("=" * 55)

print("Total RGB images:", len(images))
print("Matched XML files:", matched_files)
print("XML files without RGB image:", len(missing_images))
print("Valid tree annotations:", len(df))
print("Invalid bounding boxes:", len(invalid_boxes))

print("\nLabel counts:")
if not df.empty:
    print(df["label"].value_counts())

print("\nCSV saved at:")
print(OUTPUT_CSV)

print("\nFirst 5 annotations:")
print(df.head())

if invalid_boxes:
    print("\nInvalid box examples:")
    for item in invalid_boxes[:10]:
        print(item)

print("\nCONVERSION COMPLETED")
