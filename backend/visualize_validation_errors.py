from pathlib import Path
import pandas as pd
from PIL import Image, ImageDraw

PROJECT_DIR = Path(__file__).resolve().parent.parent

RGB_DIR = Path(r"E:\Sejal\NeonTreeEvaluation-master\evaluation\RGB")

INPUT_DIR = PROJECT_DIR / "results" / "validation_error_analysis"
OUTPUT_DIR = INPUT_DIR / "visualized_errors"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

tp = pd.read_csv(INPUT_DIR / "true_positives.csv")
fp = pd.read_csv(INPUT_DIR / "false_positives.csv")
fn = pd.read_csv(INPUT_DIR / "false_negatives.csv")
summary = pd.read_csv(INPUT_DIR / "per_image_summary.csv")

top_images = summary.sort_values("FN", ascending=False).head(5)

def draw_box(draw, coords, color, label):
    x1, y1, x2, y2 = [float(v) for v in coords]

    draw.rectangle(
        [x1, y1, x2, y2],
        outline=color,
        width=3
    )

    draw.text(
        (x1, max(0, y1 - 14)),
        label,
        fill=color,
        stroke_width=1,
        stroke_fill="black"
    )

for _, row in top_images.iterrows():

    image_name = Path(str(row["image_path"])).name
    image_path = RGB_DIR / image_name

    if not image_path.exists():
        print("Image not found:", image_path)
        continue

    image = Image.open(image_path).convert("RGB")
    draw = ImageDraw.Draw(image)

    image_tp = tp[tp["image_path"] == image_name]
    image_fp = fp[fp["image_path"] == image_name]
    image_fn = fn[fn["image_path"] == image_name]

    for _, box in image_tp.iterrows():
        draw_box(
            draw,
            [box["pred_xmin"], box["pred_ymin"],
             box["pred_xmax"], box["pred_ymax"]],
            "blue",
            "TP"
        )

    for _, box in image_fp.iterrows():
        draw_box(
            draw,
            [box["pred_xmin"], box["pred_ymin"],
             box["pred_xmax"], box["pred_ymax"]],
            "red",
            "FP"
        )

    for _, box in image_fn.iterrows():
        draw_box(
            draw,
            [box["gt_xmin"], box["gt_ymin"],
             box["gt_xmax"], box["gt_ymax"]],
            "yellow",
            "MISSED"
        )

    output_path = OUTPUT_DIR / (Path(image_name).stem + "_errors.png")
    image.save(output_path)

    print("Saved:", output_path)

print("\nVisualization completed.")
print("Output folder:", OUTPUT_DIR)