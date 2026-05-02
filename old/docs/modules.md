# 模块详解

## 1. `ortinference.py` — ONNX 推理引擎

### 类: `infer`

```python
class infer:
    def __init__(self, weights, conf, cpu_num_thread, useYolov8)
    def infer(self, img: np.ndarray) -> np.ndarray
    def preprocess(self, img) -> np.ndarray
    def soft_Non_maximum_suppression(infer_result, conf_thres, sigma, iou_thres)
```

**功能**: 加载 ONNX 模型，执行推理，返回检测结果。

**关键实现**:
- 优先使用 `DmlExecutionProvider` (DirectML)，兼容各类 GPU
- 输入预处理: BGR→RGB → transpose(HWC→CHW) → float32/255 → expand_dims
- 使用 Soft-NMS 替代标准 NMS，避免密集目标被误删
- YOLOv8 格式兼容: `[cx,cy,w,h,conf,cls*]` → `[x1,y1,x2,y2,conf,cls]`

**配置参数**:
- `conf`: 置信度阈值
- `useYolov8`: 是否使用 YOLOv8 输出格式 (需要额外转换)
- `cpu_num_thread`: CPU 线程数 (intra_op)

---

## 2. `ortmain.py` — 主推理循环

### 函数: `detect(model_args, pid)`

**功能**: GUI 启动的主推理循环，协调截图→推理→执行。

**三种推理路径**:
| 模式 | 输入尺寸 | 模型 | 后处理 |
|------|---------|------|--------|
| Aim | 320×320 | `tps_mul_s.onnx` | 找最近敌人 → PID |
| Assassin | 160×160 | `as_v9t_7_12_160.onnx` | 检测背刺 → 自动点击 |
| Missile | 原始尺寸 | `missile_v9s_6_22_320.onnx` | 检测图标 → 轨迹移动 |

**数据收集**: 推理时自动保存符合条件(高置信度)的截图到本地数据集目录，用于后续模型训练。

---

## 3. `screenshots.py` — 屏幕截图

### 核心类: `DXCamera` (在 `utils/cshot.py`)

**DXGI Desktop Duplication API 流程**:
1. `D3D11CreateDevice()` — 创建 D3D11 设备
2. `DuplicateOutput()` — 复制显示器输出
3. `AcquireNextFrame()` — 获取当前帧
4. `CopySubresourceRegion()` — 复制到 staging 纹理
5. `Map()` — 映射到内存
6. `ReleaseFrame()` — 释放帧

**截取区域**: 固定屏幕中心 320×320 区域 (或 `crop_size` 指定)

```python
# 中心区域计算
center = screen_size / 2
region = (
    center[0] - 320/2,
    center[1] - 320/2 - screen_h*0.05,  # Y 轴向上偏移
    center[0] + 320/2,
    center[1] + 320/2 - screen_h*0.05
)
```

**性能**: GPU 显存直读，典型延迟 < 5ms

---

## 4. `MyListener.py` — 输入监听与瞄准

### 函数清单

| 函数 | 功能 |
|------|------|
| `listen_key(key, model_args)` | 键盘热键处理 |
| `listen_mouse(x, y, button, pressed)` | 鼠标事件处理 |
| `Mouse_redirection(boxes, args, tpf)` | 检测框坐标→屏幕坐标映射 |
| `get_nearest_target_distance(results, w, h, yaw)` | 找最近目标偏移量 |
| `Move_Mouse(args, pid)` | PID 控制鼠标移动 |
| `PID(args, error)` | 简单 PID (旧版，已弃用) |

### 瞄准流程

```
检测框 [x1,y1,x2,y2] (推理坐标: 0~320)
    ↓
boxes_center = [(x1+x2)/2, y1*0.6 + y3*0.4]  (瞄准身体中部偏下)
    ↓
映射到屏幕坐标 = boxes_center + screen_center - crop_size/2
    ↓
找最近目标 (欧几里得距离)
    ↓
PID 计算移动量 → win32api.mouse_event 移动鼠标
```

### 压枪补偿
左键按下时 `backforce=3`，在 Y 轴方向额外向下移动，抵消枪口上跳。

---

## 5. `utils/PID.py` — 增量式 PID 控制器

### 类: `pid`

```python
class pid:
    def __init__(self, exp_val, P, I, D)
    def cmd_pid(self, sub_s) -> (output, move_dis)
    def reset()
    def update(mouse_sens, Kp, Ki, Kd)
```

**算法**: 增量式 PID
```
Δu = Kp*(e(k)-e(k-1)) + Ki*e(k) + Kd*(e(k)-2e(k-1)+e(k-2))
u(k) = u(k-1) + Δu
```

**Y 轴特殊处理**: `PIDOutput[1] += IncrementalValue[1] * 0.6` (Y 轴阻尼因子)

**防抖**: 当移动距离 ≥ `1000/sensitivity` 时自动 reset (避免大幅跳变)

---

## 6. `utils/SendInput.py` — Windows 输入 API

### 类: `Mouse` / `Keyboard`

基于 `SendInput` API 的完整封装，支持:

- **相对移动**: `Mouse.move(x, y, absolute=False)`
- **绝对移动**: `Mouse.move(x, y, absolute=True)` (坐标映射到 0~65535)
- **点击**: `Mouse.leftClick()`, `Mouse.rightClick()`, `Mouse.middleClick()`
- **侧键**: `Mouse.x1Click()`, `Mouse.x2Click()`
- **滚轮**: `Mouse.scroll(delta)`

**底层结构**: C 结构体精确映射 Windows 的 `INPUT` / `MOUSEINPUT` / `KEYBDINPUT`

---

## 7. `kalman.py` — SORT 多目标追踪

### 类: `KalmanBoxTracker` / `Sort`

**SORT (Simple Online and Realtime Tracking)**:
1. 每个目标维护一个 Kalman 滤波器 (7 维状态: [cx,cy,s,r,vcx,vcy,vs])
2. 检测与追踪器的 IOU 匹配 (匈牙利算法)
3. 追踪生命周期管理 (max_age, min_hits)

---

## 8. `utils/role_control.py` — 攻击动作

### `assassinate()`
- 模拟左键按下→随机延迟 7-10ms→左键释放→随机延迟 35-38ms
- 用于背刺/近战攻击

### `track_missile(args, x_offset, y_offset)`
- 计算导弹追踪图标的坐标偏移
- **第一步**: 向下移动补偿 (first_move_ratio 比例)
- **循环移动**: 按 move_steps 分段模拟轨迹
- 左键发射 → 延迟 → 鼠标复位 (回正)

---

## 9. `utils/cshot.py` — DXGI 底层截图

**~1000 行代码**，完整实现 DirectX 11 COM 接口的 Python ctypes 绑定:

| 类 | 功能 |
|----|------|
| `Device` | D3D11 设备管理 |
| `Output` | 显示器输出 |
| `Duplicator` | 帧复制 |
| `StageSurface` | Staging 纹理 |
| `Processor` | 像素数据提取 |
| `DXCamera` | 高层截图接口 |

---

## 10. `utils/utils.py` — TensorRT 推理 (可选)

### 类: `BaseEngine`

CUDA + TensorRT 的 YOLO 推理引擎，比 ONNX 更快但需要 NVIDIA GPU。

**使用前提**:
- `.pt` 模型转换为 `.trt` 引擎
- 需要 `pycuda` + NVIDIA TensorRT 库

---

## 11. `cv2color.py` — 传统颜色检测 (实验性)

HSV 颜色空间的红色/蓝色物体检测，使用 `cv2.findContours()`。**未集成到主流程中**。

---

## 12. `get_pos.py` — 目标筛选

| 函数 | 功能 |
|------|------|
| `get_target_type(result, target_cls)` | 按类别分离目标 |
| `get_enemy(result)` | 区分敌友 (基于 class index 15 = 队友) |
| `get_nearest_target_distance(..., yaw)` | 计算最近目标偏移 |

---

## 13. `utils/cv_utils.py` — 图像增强

| 函数 | 算法 |
|------|------|
| `CLAHE()` | 对比度受限的自适应直方图均衡化 |
| `shapen_USM_C()` | 基于 CLAHE 的 Unsharp Masking 锐化 |

用于预处理阶段的图像增强，提升低光照环境下的检测精度。
