
from pathlib import Path
import cv2

PROJECT_DIR = Path(r"E:\Sejal\panvel-tree-system")
LIST_FILE = PROJECT_DIR / "results" / "unannotated_images.txt"

OUTPUT_DIR = PROJECT_DIR / "results" / "unannotated_samples"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

image_paths = [
    Path(line.strip())
    for line in LIST_FILE.read_text(encoding="utf-8").splitlines()
    if line.strip()
]

samples = image_paths[:5]

print("Preparing 5 unannotated images...\n")

for i, image_path in enumerate(samples, start=1):
    image = cv2.imread(str(image_path))

    if image is None:
        print("Could not read:", image_path.name)
        continue

    output_path = OUTPUT_DIR / f"sample_{i}_{image_path.stem}.jpg"

    cv2.imwrite(
        str(output_path),
        image,
        [cv2.IMWRITE_JPEG_QUALITY, 95]
    )

    print(f"{i}. {image_path.name}")
    print("   Size:", image.shape)
    print("   Saved:", output_path)

print("\nPreview preparation completed.")
