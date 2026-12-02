
import pandas as pd
import xml.etree.ElementTree as ET
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent.parent

CSV_PATH = PROJECT_DIR / "data" / "neon" / "training_csv" / "train.csv"
XML_DIR = Path(r"E:\Sejal\NeonTreeEvaluation-master\annotations")

df = pd.read_csv(CSV_PATH)

# Select the first annotated image
row = df.iloc[0]
image_name = Path(row["image_path"]).name

print("\nIMAGE:", image_name)

print("\nCSV bounding box:")
print(
    "xmin:", row["xmin"],
    "ymin:", row["ymin"],
    "xmax:", row["xmax"],
    "ymax:", row["ymax"]
)

# Find the matching XML file using its filename field
matched_xml = None

for xml_path in XML_DIR.glob("*.xml"):
    root = ET.parse(xml_path).getroot()
    filename = root.findtext("filename")

    if filename == image_name:
        matched_xml = xml_path
        break

if matched_xml is None:
    print("\nMatching XML not found.")
    raise SystemExit

root = ET.parse(matched_xml).getroot()
obj = root.find("object")
box = obj.find("bndbox")

print("\nOriginal XML bounding box:")
print(
    "xmin:", box.findtext("xmin"),
    "ymin:", box.findtext("ymin"),
    "xmax:", box.findtext("xmax"),
    "ymax:", box.findtext("ymax")
)

print("\nXML FILE:", matched_xml)
print("\nCoordinate comparison completed.")
