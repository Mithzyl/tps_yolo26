"""
迁移训练: 基于 yolo26s.pt 微调 Assassin 检测模型
自动标注数据: 5 train / 2 val
"""
from ultralytics import YOLO

model = YOLO("yolo26s.pt")

results = model.train(
    data="dataset/data.yaml",
    epochs=30,
    patience=8,
    imgsz=320,
    batch=2,
    lr0=0.0005,
    lrf=0.001,
    warmup_epochs=1,
    weight_decay=0.0005,
    momentum=0.937,
    box=7.5,
    cls=0.5,
    dfl=1.5,
    # 数据增强 — 弥补样本不足
    hsv_h=0.015,
    hsv_s=0.3,
    hsv_v=0.2,
    degrees=10.0,
    translate=0.1,
    scale=0.5,
    shear=3.0,
    perspective=0.0005,
    flipud=0.3,
    fliplr=0.5,
    mosaic=0.5,
    mixup=0.1,
    copy_paste=0.1,
    # 其他
    close_mosaic=5,
    nbs=16,
    device="cpu",
    workers=0,
    project="runs",
    name="assassin_yolo26",
    exist_ok=True,
    pretrained=True,
    verbose=True,
    seed=42,
    single_cls=True,
)
