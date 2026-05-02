# YOLO-v8 Apex Aim Assist — 项目文档

## 项目概述

基于 **YOLOv8 + ONNX Runtime** 的实时目标检测辅助瞄准工具，主要用于 Apex Legends 等 TPS/FPS 游戏的辅助瞄准。支持三种功能模式：**自动瞄准、自动背刺、导弹追踪**。

## 技术栈

| 层级 | 技术 |
|------|------|
| 模型推理 | ONNX Runtime (DirectML / CUDA) |
| 深度学习框架 | PyTorch + Ultralytics YOLO |
| 屏幕截图 | DXGI Desktop Duplication API (GPU 加速) |
| 鼠标控制 | Win32 `SendInput` / `mouse_event` |
| 鼠标平滑 | 增量式 PID 控制器 |
| GUI | PyQt5 |
| 目标追踪 | SORT 算法 (Kalman + 匈牙利匹配) |
| 可选加速 | TensorRT (CUDA) |

## 目录结构

```
Yolo-v8-Apex-Aim-assist-master/
├── docs/                       # 📖 项目文档
│   ├── README.md               #   文档索引
│   ├── architecture.md         #   架构设计
│   ├── modules.md              #   模块详解
│   ├── data-flow.md            #   数据流
│   └── models.md               #   模型说明
│
├── app.py                      # PyQt5 GUI 主入口
├── ortmain.py                  # ONNX 推理主循环 (GUI 使用)
├── main.py                     # 原始 CLI 主循环 (旧版)
├── ortinference.py             # ONNX Runtime 推理类
├── predict.py                  # PyTorch 预测封装
├── args_.py                    # 参数解析 & ModelArgs
├── screenshots.py              # 屏幕截图入口
├── MyListener.py               # 鼠标键盘监听 + 瞄准逻辑
├── kalman.py                   # SORT 多目标追踪
├── get_pos.py                  # 目标筛选
├── cv2color.py                 # 传统颜色检测 (实验)
│
├── utils/                      # 工具模块
│   ├── cshot.py                # DXGI 截图实现 (核心)
│   ├── PID.py                  # 增量式 PID 控制器
│   ├── SendInput.py            # Windows SendInput API 封装
│   ├── mouse_v.py              # 鼠标/键盘底层输入
│   ├── role_control.py         # 攻击动作控制 (背刺/导弹)
│   ├── cv_utils.py             # 图像增强 (CLAHE/USM)
│   └── utils.py                # TensorRT 推理引擎
│
├── Model/                      # 模型文件
│   ├── *.onnx                  # ONNX 模型 (14+ 个)
│   ├── *.pt                    # PyTorch 模型
│   └── assassin.py             # 背刺专属动作逻辑
│
├── ui/                         # UI 组件 (空)
├── ultralytics/                # YOLOv8 库 (本地副本)
├── requirements.txt            # Python 依赖
└── README.md                   # 原始 README
```

## 三种功能模式

| 模式 | 快捷键 | 功能描述 |
|------|--------|----------|
| **瞄准** (Aim) | `F1` | 检测敌人 → PID 控制 → 鼠标跟随目标 |
| **背刺** (Assassin) | `F2` | 检测背刺机会 → 自动左键连击 |
| **导弹追踪** (Missile Track) | `F3` | 检测追踪图标 → 计算偏移 → 模拟轨迹移动 |

## 快捷键总览

| 按键 | 功能 |
|------|------|
| `鼠标右键` 按住 | 开始检测 (瞄准) |
| `鼠标左键` 按下 | 开始检测 + 压枪补偿 |
| `End` | 切换检测开关 |
| `F1` | 切换瞄准模式 |
| `F2` | 切换背刺模式 |
| `F3` | 切换导弹追踪模式 |
| `Home` | 停止程序监听 |

## 快速开始

```bash
pip install -r requirements.txt
python app.py    # GUI 版本
# 或
python main.py   # CLI 版本
```

## 核心依赖

```
numpy, opencv-python, pyautogui, pynput, pywin32
onnxruntime, PyQt5, filterpy, scipy
torch (可选), pycuda (TensorRT 可选)
```
