"""
Step 1: 用 ONNX 生产模型 (as_v9t_7_12_160.onnx) 自动标注 assassin 图片。
Step 2: 构建 YOLO 格式数据集结构。
"""
import os
import shutil
from pathlib import Path
from ultralytics import YOLO

# ===== 路径配置 =====
BASE_DIR = Path(r"f:/yolo26")
IMAGE_DIR = BASE_DIR / "images" / "assassin"
ONNX_MODEL = BASE_DIR / "old" / "Model" / "as_v9t_7_12_160.onnx"
DATASET_DIR = BASE_DIR / "dataset"
TRAIN_IMAGES = DATASET_DIR / "images" / "train"
TRAIN_LABELS = DATASET_DIR / "labels" / "train"
VAL_IMAGES   = DATASET_DIR / "images" / "val"
VAL_LABELS   = DATASET_DIR / "labels" / "val"

ASSASSIN_CLASS = 80   # assassin 类别 ID
CONF = 0.5            # 置信度阈值 (标注用)
IMGSZ = 160           # ONNX 模型输入尺寸

# ===== 清理并重建数据集目录 =====
for d in [TRAIN_IMAGES, TRAIN_LABELS, VAL_IMAGES, VAL_LABELS]:
    if d.exists():
        shutil.rmtree(d)
    d.mkdir(parents=True, exist_ok=True)

# ===== 加载 ONNX 模型 =====
print(f"Loading ONNX model: {ONNX_MODEL}")
model = YOLO(str(ONNX_MODEL), task='detect')
print(f"  Classes: {model.names}")

# ===== 推理 & 生成标签 =====
image_files = sorted(IMAGE_DIR.glob("*.jpg"))
print(f"\nProcessing {len(image_files)} images...\n")

labeled_count = 0
results_map = {}

for img_path in image_files:
    results = model(str(img_path), conf=CONF, imgsz=IMGSZ, verbose=False)
    result = results[0]

    boxes = result.boxes
    if boxes is None or len(boxes) == 0:
        print(f"  [{img_path.name}]  ⚠ 无检测结果 → 跳过")
        continue

    # 筛选 assassin 类 (class=80) 的框
    cls_ids = boxes.cls.cpu().numpy().astype(int)
    xywhn   = boxes.xywhn.cpu().numpy()
    confs   = boxes.conf.cpu().numpy()

    assassin_mask = cls_ids == ASSASSIN_CLASS
    if not assassin_mask.any():
        print(f"  [{img_path.name}]  ⚠ 未检测到 assassin → 跳过")
        continue

    ass_xywhn = xywhn[assassin_mask]
    ass_confs = confs[assassin_mask]

    # 生成 YOLO 标签: class x_center y_center width height (归一化, x_center/y_center/width/height < 1)
    labels = []
    for i, (box, conf) in enumerate(zip(ass_xywhn, ass_confs)):
        cx, cy, w, h = box
        # 裁剪到 [0, 1]
        cx = max(0, min(1, cx)); cy = max(0, min(1, cy))
        w  = max(0, min(1, w));  h  = max(0, min(1, h))
        labels.append(f"{ASSASSIN_CLASS} {cx:.6f} {cy:.6f} {w:.6f} {h:.6f}")
        print(f"  [{img_path.name}]  assassin #{i+1}  conf={conf:.3f}  box=[{cx:.3f}, {cy:.3f}, {w:.3f}, {h:.3f}]")

    results_map[img_path] = labels
    labeled_count += 1

# ===== 分配 train/val (前5张 train, 后2张 val) =====
labeled_files = list(results_map.keys())
train_files = labeled_files[:5]
val_files   = labeled_files[5:]

for img_path in train_files:
    shutil.copy(img_path, TRAIN_IMAGES / img_path.name)
    label_path = TRAIN_LABELS / (img_path.stem + ".txt")
    with open(label_path, "w") as f:
        f.write("\n".join(results_map[img_path]))

for img_path in val_files:
    shutil.copy(img_path, VAL_IMAGES / img_path.name)
    label_path = VAL_LABELS / (img_path.stem + ".txt")
    with open(label_path, "w") as f:
        f.write("\n".join(results_map[img_path]))

# ===== 创建 data.yaml =====
data_yaml = DATASET_DIR / "data.yaml"
data_yaml.write_text(f"""# Assassin Detection Dataset (auto-labeled)
path: {DATASET_DIR.as_posix()}
train: images/train
val: images/val

nc: 1
names: ['assassin']
""")

print(f"\n{'='*50}")
print(f"✅ Auto-labeling complete!")
print(f"   Labeled images: {labeled_count}/{len(image_files)}")
print(f"   Train: {len(train_files)} images  →  {TRAIN_IMAGES}")
print(f"   Val:   {len(val_files)} images  →  {VAL_IMAGES}")
print(f"   Data config:  {data_yaml}")
print(f"{'='*50}")
