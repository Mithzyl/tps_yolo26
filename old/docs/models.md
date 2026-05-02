# 模型说明

## 模型目录: `Model/`

### 模型命名规则

```
{用途}_{架构}_{日期}_{输入尺寸}.{格式}

示例:
  as_v9t_7_12_160.onnx
  │   │   │  │  └── 输入尺寸: 160×160
  │   │   │  └──── 日期: 7月12日
  │   │   └─────── 架构: YOLOv8/v9 (n/s/t = nano/small/tiny)
  │   └─────────── 用途: assassin (背刺)
  └─────────────── 文件类型: ONNX Runtime

  tps_mul_s.onnx
  │   │   └── small 模型
  │   └────── multi-class (多目标分类)
  └────────── Third-Person Shooter (第三人称射击)
```

### 模型分类

#### 1. 目标检测模型 (Aim)

| 文件名 | 格式 | 输入尺寸 | 说明 |
|--------|------|---------|------|
| `tps_mul_s.onnx` | ONNX | 320 | **默认瞄准模型**, 多目标分类 |
| `tps_2_25_320.onnx` | ONNX | 320 | 早期版本 |
| `tps_s_2_29_320.onnx` | ONNX | 320 | small 架构 |
| `tps_s_4_1_320.onnx` | ONNX | 320 | small 架构新版 |
| `tps_v9t_6_21_160.onnx` | ONNX | 160 | v9 tiny，低分辨率快速版 |
| `apex_8n.pt` | PyTorch | 640 | Apex nano 模型 (YOLOv8) |
| `apex_8s.pt` | PyTorch | 640 | Apex small 模型 |
| `apex_8m.pt` | PyTorch | 640 | Apex medium 模型 |
| `pubg_8n.pt` | PyTorch | 640 | PUBG nano 模型 |

#### 2. 背刺检测模型 (Assassin)

| 文件名 | 格式 | 输入尺寸 | 说明 |
|--------|------|---------|------|
| `as_v9t_7_12_160.onnx` | ONNX | 160 | **默认背刺模型** (v9 tiny) |
| `as_v9t_7_7_160.onnx` | ONNX | 160 | 早期版本 |
| `as_v9t_7_12_192.onnx` | ONNX | 192 | 192 分辨率 |
| `as_v9s_6_25_160.onnx` | ONNX | 160 | v9 small |
| `as_v9s_6_25_320.onnx` | ONNX | 320 | v9 small 高分辨率 |
| `as_t_v9_6_19_160.onnx` | ONNX | 160 | v9 tiny 早期 |
| `as_s_v9_6_19_160.onnx` | ONNX | 160 | v9 small 早期 |
| `as_s_2_25_320.pt` | PyTorch | 320 | PyTorch 版本 |
| `as_n_*.onnx` | ONNX | 160/192/320 | nano 系列 |

#### 3. 导弹追踪模型 (Missile Track)

| 文件名 | 格式 | 输入尺寸 | 说明 |
|--------|------|---------|------|
| `missile_v9s_6_22_320.onnx` | ONNX | 320 | **默认导弹模型** (v9 small) |
| `missile_v9s_6_23_192.onnx` | ONNX | 192 | 192 分辨率 |
| `missile_v9t_6_22_160.onnx` | ONNX | 160 | v9 tiny 低分辨率 |
| `missile_v9t_6_22_192.onnx` | ONNX | 192 | v9 tiny |
| `missile_v9t_6_22_320.onnx` | ONNX | 320 | v9 tiny 高分辨率 |
| `missile_v9t_6_22_320_label.onnx` | ONNX | 320 | 带标签版本 |
| `missile_v9t_6_23_192.onnx` | ONNX | 192 | 更新版本 |

### 推理引擎选择

| 引擎 | 格式 | 适用 GPU | 速度 |
|------|------|----------|------|
| ONNX Runtime (DirectML) | `.onnx` | AMD / Intel / NVIDIA | 快 |
| ONNX Runtime (CUDA) | `.onnx` | NVIDIA only | 很快 |
| PyTorch | `.pt` | CUDA GPU | 中等 |
| TensorRT | `.trt` | NVIDIA only | 最快 (需手动转换) |

### 默认配置

```python
# args_.py 的默认值
model_dir = "./Model"

# Aim 模型
onnxmodel = "tps_mul_s.onnx"    # 多目标检测
conf = 0.32                      # 置信度阈值
target_index = 0                 # 目标类别 (敌人)

# Assassin 模型
asmodel = "as_v9t_7_12_160.onnx" # 背刺检测
asconf = 0.92                     # 背刺置信度 (高阈值防误判)
assassin_index = 80               # 背刺图标 class

# Missile 模型
msmodel = "missile_v9s_6_22_320.onnx" # 导弹追踪
msconf = 0.93                          # 导弹置信度 (高阈值)
missile_track_index = 81               # 追踪图标 class
```

### 模型输入规格

| 模型类型 | 典型输入尺寸 | 通道 | 像素格式 |
|----------|-------------|------|----------|
| Aim | 320×320 | 3 (RGB) | float32 [0,1] |
| Assassin | 160×160 | 3 (RGB) | float32 [0,1] |
| Missile | 320×320 | 3 (RGB) | float32 [0,1] |
| PyTorch | 640×640 | 3 (BGR) | uint8 [0,255] |

### 类别体系

根据模型不同，类别定义不同。目标检测模型通常包含:

```
0: enemy (敌人)
1-8: 不同角色/兵种
15: teammate (队友)
80: assassin_backstab (背刺图标)
81: missile_track (导弹追踪图标)
```

### 如何训练自定义模型

参考原始 README:
- 训练数据集: [Roboflow Apex YOLOv6](https://universe.roboflow.com/apex-esoic/apexyolov6)
- 使用 `ultralytics/train.py` 训练 (在 `ultralytics/` 目录中)
- 训练后导出为 ONNX: `model.export(format='onnx')`

### TensorRT 加速

如需使用 TensorRT (仅 NVIDIA GPU):
1. 安装 TensorRT: 
   ```bash
   pip install nvidia-pyindex
   pip install --upgrade nvidia-tensorrt
   pip install pycuda
   ```
2. 转换模型: 使用 [TensorRT-For-YOLO-Series](https://github.com/Linaom1214/TensorRT-For-YOLO-Series) 将 `.pt` 转为 `.trt`
3. 将 `.trt` 文件放入 `Model/` 目录
4. 在 `args_.py` 中设置 `model = "xxx.trt"`
