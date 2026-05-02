# 架构设计

## 整体架构图

```
┌─────────────────────────────────────────────────────────────┐
│                        app.py (GUI)                          │
│  ┌─────────────┐  ┌──────────┐  ┌──────────┐  ┌─────────┐  │
│  │ 灵敏度滑条  │  │ PID参数  │  │ 导弹设置 │  │ 开始/停 │  │
│  └─────────────┘  └──────────┘  └──────────┘  └────┬────┘  │
│                                                     │       │
│                    ModelArgs (共享状态)              │       │
└─────────────────────────────────────────────────────┼───────┘
                                                      │
                                              Thread 启动
                                                      │
                                                      ▼
┌─────────────────────────────────────────────────────────────┐
│                    ortmain.py (主循环)                        │
│                                                              │
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────┐   │
│  │ 键盘/鼠标监听 │    │   屏幕截图    │    │  模型推理    │   │
│  │ MyListener   │    │ screenshots  │    │ ortinference │   │
│  └──────┬───────┘    └──────┬───────┘    └──────┬───────┘   │
│         │                   │                   │           │
│    状态控制:             DXGI API           ONNX Runtime     │
│    Start_detection      GPU加速截图         DirectML/CUDA   │
│    Listen               320×320 BGR        Soft-NMS         │
│         │                   │                   │           │
│         └───────────────────┼───────────────────┘           │
│                             │                               │
│                    推理结果 boxes                            │
│                             │                               │
│              ┌──────────────┼──────────────┐                │
│              ▼              ▼              ▼                │
│         Aim 模式      Assassin 模式    Missile 模式          │
│        找最近敌人      检测背刺图标     检测追踪图标          │
│         PID 移动       自动点击连击     轨迹模拟移动          │
└─────────────────────────────────────────────────────────────┘
```

## 设计理念

### 1. 实时性能优先

- **GPU 加速截图**: 使用 DXGI Desktop Duplication API 直接从显卡帧缓冲区获取画面，延迟 < 5ms
- **ONNX Runtime**: 比 PyTorch 推理更快，支持 DirectML (AMD/Intel GPU) 和 CUDA (NVIDIA)
- **低分辨率推理**: 输入尺寸 160~320px，在精度和速度间平衡

### 2. 模块解耦

| 模块 | 职责 | 依赖 |
|------|------|------|
| `ortinference.py` | ONNX 模型加载与推理 | 无业务依赖 |
| `screenshots.py` | 屏幕截图 | `utils/cshot.py` |
| `MyListener.py` | 输入监听与瞄准 | `utils/PID.py`, `utils/SendInput.py` |
| `role_control.py` | 攻击动作 | `utils/SendInput.py` |
| `args_.py` | 参数/配置管理 | 无 |

### 3. 两种运行模式

| 模式 | 入口 | 适用场景 |
|------|------|----------|
| **GUI 模式** | `app.py` → `ortmain.py` | 实时调整参数，可视化检测 |
| **CLI 模式** | `main.py` (旧版) | 脚本化运行，参数固定 |

### 4. 状态管理

核心状态通过两个全局变量 + ModelArgs 控制：

```
MyListener 全局状态:
  Start_detection: bool  → 是否正在检测 (鼠标按下触发)
  Listen:          bool  → 程序是否继续运行 (Home 键退出)

ModelArgs 实例:
  signal:          bool  → 整体信号 (GUI 开始/停止按钮)
  aim:             bool  → 瞄准模式 (F1)
  assassin:        bool  → 背刺模式 (F2)
  missile_track:   bool  → 导弹追踪模式 (F3)
  mouse_sens:      int   → 鼠标灵敏度
  Kp/Ki/Kd:        float → PID 参数
  move_steps:      int   → 导弹移动步数
```

## 关键设计决策

### 截图区域: 固定屏幕中心

```python
# 始终截取屏幕中心区域, 根据 crop_size 参数决定大小
screen_center = screen_size / 2
# Y 轴向上偏移 5% (瞄准点通常在屏幕中心偏下)
y_offset = screen_height * 0.05
```

### PID 控制: 增量式

使用增量式 PID 而非位置式 PID，避免积分饱和，输出更平滑：

```
增量 = Kp*(e(k)-e(k-1)) + Ki*e(k) + Kd*(e(k)-2e(k-1)+e(k-2))
```

### Soft-NMS: 替代标准 NMS

使用 Soft-NMS (sigma=0.9) 保留更多重叠检测框，对密集目标场景更友好。
