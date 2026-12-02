
from pathlib import Path
import pandas as pd
from PIL import Image, ImageDraw

PROJECT_DIR = Path(r"E:\Sejal\panvel-tree-system")

CSV_PATH = (
    PROJECT_DIR / "results" / "unseen_epoch3"
    / "epoch3_unseen_predictions.csv"
)

IMAGE_DIR = PROJECT_DIR / "data" / "unseen_images" / "neon"

OUTPUT_DIR = (
    PROJECT_DIR / "results" / "unseen_epoch3_nms"
)

ANNOTATED_DIR = OUTPUT_DIR / "annotated_images"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
ANNOTATED_DIR.mkdir(parents=True, exist_ok=True)

# NMS settings
IOU_THRESHOLD = 0.5

df = pd.read_csv(CSV_PATH)

if df.empty:
    raise RuntimeError("Prediction CSV is empty.")

required = [
    "xmin", "ymin", "xmax", "ymax",
    "score", "image_name"
]

for column in required:
    if column not in df.columns:
        raise RuntimeError(f"Missing column: {column}")

def calculate_iou(box1, box2):
    x1 = max(box1[0], box2[0])
    y1 = max(box1[1], box2[1])
    x2 = min(box1[2], box2[2])
    y2 = min(box1[3], box2[3])

    intersection = max(0, x2 - x1) * max(0, y2 - y1)

    area1 = max(0, box1[2] - box1[0]) * max(0, box1[3] - box1[1])
    area2 = max(0, box2[2] - box2[0]) * max(0, box2[3] - box2[1])

    union = area1 + area2 - intersection

    return intersection / union if union > 0 else 0


def apply_nms(group, threshold):
    group = group.sort_values("score", ascending=False)

    boxes = group[
        ["xmin", "ymin", "xmax", "ymax"]
    ].values.tolist()

    scores = group["score"].tolist()

    keep = []

    while boxes:
        best_index = max(
            range(len(scores)),
            key=lambda i: scores[i]
        )

        keep.append(group.index[best_index])

        best_box = boxes[best_index]

        remaining = [
            i for i in range(len(boxes))
            if i != best_index
        ]

        new_boxes = []
        new_scores = []
        new_indices = []

        for i in remaining:
            overlap = calculate_iou(best_box, boxes[i])

            if overlap <= threshold:
                new_boxes.append(boxes[i])
                new_scores.append(scores[i])
                new_indices.append(group.index[i])

        boxes = new_boxes
        scores = new_scores
        group = group.loc[new_indices]

    return df.loc[keep].copy()


# Apply NMS separately to each image
filtered_groups = []

for image_name, group in df.groupby("image_name"):
    filtered = apply_nms(group, IOU_THRESHOLD)
    filtered_groups.append(filtered)

    print(
        f"{image_name}: "
        f"{len(group)} before -> {len(filtered)} after"
    )

filtered_df = pd.concat(filtered_groups, ignore_index=True)

# Save filtered predictions separately
filtered_csv = OUTPUT_DIR / "epoch3_nms_predictions.csv"
filtered_df.to_csv(filtered_csv, index=False)

# Generate annotated images using filtered predictions
for image_name, results in filtered_df.groupby("image_name"):

    image_path = IMAGE_DIR / image_name

    if not image_path.exists():
        print("Image not found:", image_name)
        continue

    with Image.open(image_path) as source:
        image = source.convert("RGB")

    draw = ImageDraw.Draw(image)

    for _, row in results.iterrows():
        x1 = int(row["xmin"])
        y1 = int(row["ymin"])
        x2 = int(row["xmax"])
        y2 = int(row["ymax"])

        draw.rectangle(
            [(x1, y1), (x2, y2)],
            outline="red",
            width=3
        )

        draw.text(
            (x1, max(0, y1 - 15)),
            f"{float(row['score']):.2f}",
            fill="yellow"
        )

    output_path = (
        ANNOTATED_DIR /
        f"{Path(image_name).stem}_nms.png"
    )

    image.save(output_path)

print("\n========== NMS COMPLETE ==========")
print("Original detections:", len(df))
print("Detections after NMS:", len(filtered_df))
print("Boxes removed:", len(df) - len(filtered_df))
print(
    "Percentage removed:",
    round((len(df) - len(filtered_df)) / len(df) * 100, 2),
    "%"
)
print("Filtered CSV:", filtered_csv)
print("Annotated images:", ANNOTATED_DIR)
