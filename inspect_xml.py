
from pathlib import Path
import xml.etree.ElementTree as ET

ROOT = Path(r"E:\Sejal\NeonTreeEvaluation-master")

ANNOTATION_DIR = ROOT / "annotations"
RGB_DIR = ROOT / "evaluation" / "RGB"

# Get RGB images only
rgb_images = []

for ext in ["*.tif", "*.tiff", "*.jpg", "*.jpeg", "*.png"]:
    rgb_images.extend(RGB_DIR.rglob(ext))

# Match image names with XML names
rgb_stems = {image.stem for image in rgb_images}

matched_xml = [
    xml for xml in ANNOTATION_DIR.rglob("*.xml")
    if xml.stem in rgb_stems
]

print("Matched RGB/XML pairs:", len(matched_xml))

# Inspect first 3 XML files
for xml_file in matched_xml[:3]:

    print("\n" + "=" * 60)
    print("XML FILE:", xml_file.name)

    tree = ET.parse(xml_file)
    root = tree.getroot()

    print("Root tag:", root.tag)

    filename = root.findtext("filename")
    print("Filename:", filename)

    size = root.find("size")

    if size is not None:
        print("Image width:", size.findtext("width"))
        print("Image height:", size.findtext("height"))

    objects = root.findall("object")

    print("Number of annotated trees:", len(objects))

    for index, obj in enumerate(objects[:5], start=1):

        print("\nTree:", index)
        print("Label:", obj.findtext("name"))

        box = obj.find("bndbox")

        if box is not None:
            print(
                "Bounding box:",
                box.findtext("xmin"),
                box.findtext("ymin"),
                box.findtext("xmax"),
                box.findtext("ymax")
            )

print("\nXML INSPECTION COMPLETED")
