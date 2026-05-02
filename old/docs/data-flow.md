# 数据流

## 主循环时序 (一帧)

```
┌──────────────────────────────────────────────────────────────┐
│ 第 N 帧                                                      │
├──────────────────────────────────────────────────────────────┤
│                                                              │
│  1. 读取状态                                                  │
│     Start_detection, Listen = get_S_L()                      │
│     (鼠标是否按下 / 键盘是否退出)                              │
│                                                              │
│  2. 屏幕截图                                                  │
│     img = take_shots(args)                                   │
│     ┌──────────────────────────────────────┐                 │
│     │  DXGI Desktop Duplication            │                 │
│     │  GPU VRAM → D3D11Texture → numpy    │                 │
│     │  输出: (320, 320, 3) BGR uint8      │                 │
│     │  耗时: 3-5ms                         │                 │
│     └──────────────────────────────────────┘                 │
│                                                              │
│  3. 等待 (args.wait, 默认 0)                                  │
│                                                              │
│  4. ONNX 推理                                                 │
│     result = ort.infer(img)                                  │
│     ┌──────────────────────────────────────┐                 │
│     │  预处理:                              │                 │
│     │    BGR→RGB, HWC→CHW, /255, expand    │                 │
│     │  推理:                                │                 │
│     │    ONNX Runtime (DirectML/CUDA)      │                 │
│     │  后处理:                              │                 │
│     │    Soft-NMS (conf=0.32, sigma=0.9)   │                 │
│     │  输出: [[x1,y1,x2,y2,conf,cls], ...] │                 │
│     │  耗时: 5-15ms                        │                 │
│     └──────────────────────────────────────┘                 │
│                                                              │
│  5. 根据模式处理结果                                          │
│     ┌──────────────────────────────────────┐                 │
│     │  Aim 模式:                            │                 │
│     │    找最近目标 → 屏幕坐标映射           │                 │
│     │    → PID 计算 → mouse_event 移动      │                 │
│     │                                      │                 │
│     │  Assassin 模式:                       │                 │
│     │    检测背刺图标 → 自动点击连击         │                 │
│     │    → 保存截图到训练集                 │                 │
│     │                                      │                 │
│     │  Missile 模式:                        │                 │
│     │    检测追踪图标 → 坐标偏移计算         │                 │
│     │    → 轨迹移动 → 发射                   │                 │
│     └──────────────────────────────────────┘                 │
│                                                              │
│  6. 可视化 (可选)                                             │
│     绘制检测框 + FPS → cv2.imshow                              │
│                                                              │
│  总耗时: ~15-25ms → FPS: 40-66                               │
└──────────────────────────────────────────────────────────────┘
```

## 坐标系统转换链

```
游戏世界 → 屏幕像素 → 截图像素 → 推理坐标 → 屏幕偏移 → 鼠标移动
```

### 详细转换

```
1. 屏幕分辨率: (1920, 1080)
2. 截图区域:   (screen_center ± 160, screen_center ± 160 + y_offset)
   即:          [(800, 430), (1120, 590)]  (320×320)
3. 推理结果:   [x1, y1, x2, y2] 的范围是 [0, 320]
4. 目标中心:   center = [(x1+x2)/2, y1*0.6 + y2*0.4]
5. 屏幕坐标:   center + start_point
               start_point = screen_center - 320/2 - [0, screen_h*0.05]
6. 鼠标偏移:   destination - current_mouse_pos
7. PID 输出:   增量式 PID 计算 → mouse_event(MOVE, dx, dy)
```

## 状态机

```
                    ┌─────────────────┐
                    │   程序启动       │
                    └────────┬────────┘
                             │
                    ┌────────▼────────┐
           Home键   │                 │
         ┌─────────│   Listen=True   │
         │         │   Start=False   │
         ▼         └────────┬────────┘
    ┌─────────┐             │
    │ 退出程序 │     鼠标按下│/ 松开
    └─────────┘             │
                    ┌────────▼────────┐
                    │                 │
                    │   Start=True   │
                    │  (正在检测)     │
                    └────────┬────────┘
                             │
              ┌──────────────┼──────────────┐
              ▼              ▼              ▼
         F1: aim=true   F2: assassin    F3: missile
         F2: assassin   F1: aim=false   F1: aim=false
         F3: missile    F3: missile     F2: assassin
         (互斥)         (互斥)          (互斥)
```

## 线程模型

```
主线程 (GUI)                  检测线程 (ortmain.detect)
    │                              │
    │  PyQt5 事件循环              │  while Listen:
    │  ┌─────────────────┐         │    ├─ 截图
    │  │ 按钮/滑条 交互  │         │    ├─ 推理
    │  │ 参数实时调整    │         │    ├─ 动作执行
    │  └─────────────────┘         │    └─ 可视化
    │                              │
    │  ModelArgs (共享)            │  读取 ModelArgs
    │  写入: signal, aim,          │  读取: mylistener 全局状态
    │        Kp, Ki, Kd ...        │
    │                              │
    ├──────────────────────────────┤
    │                              │
监听线程 (listeners)              MouseMover 线程 (可选，已注释)
    │                              │
    │  pynput.Listener             │  while Listen:
    │  键盘 + 鼠标事件             │    等待 destination 更新
    │  修改全局状态:               │    Move_Mouse(args, pid)
    │    Start_detection, Listen   │
```

## 模型推理细节

### 预处理流水线 (ortinference.infer)

```python
def preprocess(img):
    img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)    # 颜色空间转换
    img = img.transpose(2, 0, 1)                    # HWC → CHW
    img = img.astype(np.float32) / 255.0            # 归一化
    img = np.expand_dims(img, axis=0)               # 添加 batch 维度
    return img  # shape: (1, 3, H, W)
```

### Soft-NMS 后处理

标准 NMS 的改进版本，对于与最高分框重叠的框，不是直接删除，而是降低其置信度：

```
s_i = s_i * exp(-iou(M, b_i)² / sigma)

sigma=0.9 (越大越宽松，保留越多框)
iou_thres=0.5 (低于此置信度的框被删除)
```

### 输出格式

```
YOLOv8 输出: [batch, num_boxes, 4+1+num_classes]
  → 转置 → [num_boxes, batch, 4+1+num_classes]
  → 提取置信度 → 插入第4列
  → 过滤 → Soft-NMS
  → 返回: [[x1, y1, x2, y2, conf, cls], ...]
```

## 鼠标移动策略

### 1. PID 模式 (`args.pid=True`, 默认)

```
目标位置 (destination) = 映射到屏幕坐标的最远检测框中心

PID 计算:
    error = destination - system_output
    increment = Kp*(e-e_last) + Ki*e + Kd*(e-2*e_last+e_last_last)
    
    输出 = 输出 + increment  (累积)
    
    如果 |输出| >= 1000/sensitivity → reset

mouse_event(MOVE, int(output[0]), int(output[1]))
```

### 2. 简单模式 (`args.pid=False`)

```
如果距离 ≤ 2: 不动
如果距离 ≤ width*2/3: 移动一半
否则:
    分 smooth 步平滑移动
    每步延迟 0.01/smooth 秒
    总延迟 2.4/game_fps 秒
```
