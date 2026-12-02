
from pathlib import Path

ROOT = Path(r"E:\Sejal\NeonTreeEvaluation-master")

EVALUATION_DIR = ROOT / "evaluation"
ANNOTATION_DIR = ROOT / "annotations"

print("NEON DATASET INSPECTION")
print("=" * 50)

# Show actual root folders
print("\n1. Dataset folders:")

for item in sorted(ROOT.iterdir()):
    print(item.name, "(folder)" if item.is_dir() else "(file)")

# Check evaluation folder
print("\n2. Evaluation folder:")
print("Exists:", EVALUATION_DIR.exists())

extensions = [
    "*.jpg", "*.jpeg", "*.png", "*.tif", "*.tiff"
]

evaluation_images = []

if EVALUATION_DIR.exists():
    for ext in extensions:
        evaluation_images.extend(EVALUATION_DIR.rglob(ext))

print("Evaluation images:", len(evaluation_images))

# Check annotations
print("\n3. Annotation folder:")
print("Exists:", ANNOTATION_DIR.exists())

xml_files = []

if ANNOTATION_DIR.exists():
    xml_files = list(ANNOTATION_DIR.rglob("*.xml"))

print("XML annotation files:", len(xml_files))

# Match filenames
image_stems = {
    image.stem.lower(): image
    for image in evaluation_images
}

xml_stems = {
    xml.stem.lower(): xml
    for xml in xml_files
}

matched = set(image_stems) & set(xml_stems)
unmatched_xml = set(xml_stems) - set(image_stems)
unannotated_images = set(image_stems) - set(xml_stems)

print("\n4. Matching results:")
print("Matched image/XML pairs:", len(matched))
print("XML without matching evaluation image:", len(unmatched_xml))
print("Evaluation images without XML:", len(unannotated_images))

print("\n5. Sample matched files:")

for name in sorted(matched)[:10]:
    print("\nImage:", image_stems[name])
    print("XML:", xml_stems[name])

print("\n6. Sample unmatched XML files:")

for name in sorted(unmatched_xml)[:10]:
    print(xml_stems[name])

print("\n7. Sample evaluation images without XML:")

for name in sorted(unannotated_images)[:10]:
    print(image_stems[name])

print("\nINSPECTION COMPLETED")
