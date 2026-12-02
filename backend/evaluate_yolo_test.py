from ultralytics import YOLO

model = YOLO(
    r"runs/tree_seg/yolo11s_seg_neon_v1/weights/best.pt"
)

results = model.val(
    data=r"datasets/neon_yolo_seg_final/data.yaml",
    split="test",
    imgsz=416,
    batch=2,
    device="cpu",
    workers=0
)

print("\nTEST RESULTS")
print("Box:", results.box)
print("Segmentation:", results.seg)