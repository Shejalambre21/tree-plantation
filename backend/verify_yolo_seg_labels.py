
from pathlib import Path
import cv2

PROJECT = Path(r"E:\Sejal\panvel-tree-system")
DATASET = PROJECT / "datasets/neon_yolo_seg_final"

splits = ["train", "val", "test"]

total_images = 0
total_labels = 0
total_errors = 0

for split in splits:

    image_dir = DATASET / "images" / split
    label_dir = DATASET / "labels" / split

    images = list(image_dir.glob("*"))
    errors = []
    instance_count = 0

    for image_path in images:

        if not image_path.is_file():
            continue

        label_path = label_dir / (image_path.stem + ".txt")

        if not label_path.exists():
            errors.append(f"Missing label: {image_path.name}")
            continue

        image = cv2.imread(str(image_path))

        if image is None:
            errors.append(f"Unreadable image: {image_path.name}")
            continue

        lines = label_path.read_text(
            encoding="utf-8"
        ).strip().splitlines()

        if not lines or lines == [""]:
            errors.append(f"Empty label: {image_path.name}")
            continue

        for line_number, line in enumerate(lines, start=1):

            try:
                values = [float(x) for x in line.split()]

                if len(values) < 7:
                    raise ValueError("Too few polygon values")

                if values[0] != 0:
                    raise ValueError("Incorrect class ID")

                coords = values[1:]

                if len(coords) % 2 != 0:
                    raise ValueError("Odd coordinate count")

                if len(coords) < 6:
                    raise ValueError("Less than 3 polygon points")

                if any(x < 0 or x > 1 for x in coords):
                    raise ValueError("Coordinates outside 0-1")

                instance_count += 1

            except Exception as e:
                errors.append(
                    f"{image_path.name}, line {line_number}: {e}"
                )

    total_images += len(images)
    total_labels += instance_count
    total_errors += len(errors)

    print(f"\n========== {split.upper()} ==========")
    print("Images:", len(images))
    print("Valid polygons:", instance_count)
    print("Errors:", len(errors))

    for error in errors[:10]:
        print("ERROR:", error)

print("\n========== FINAL VERIFICATION ==========")
print("Total images:", total_images)
print("Total valid polygons:", total_labels)
print("Total errors:", total_errors)
