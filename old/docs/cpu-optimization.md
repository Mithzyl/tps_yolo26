# CPU 性能优化日志

> **日期**: 2025-05-01  
> **优化目标**: F2 (Assassin模式) 开启后帧率从 ~200 FPS 降至 ~120 FPS，同时降低 CPU 占用

## 问题诊断

| 指标 | 优化前 | 问题 |
|------|--------|------|
| F2 模式帧率 | ~200 FPS | `args.wait` 默认为 0，无帧率限制 |
| 无目标时空转 | 全速推理循环 | CPU 空转浪费 |
| ONNX inter_op 线程 | 8 线程 | 160×160 小模型无需多线程调度 |
| ONNX intra_op 线程 | 2 线程 | 小模型单线程足够 |
| 线程自旋等待 | 开启 | CPU 空转等待 GPU 完成 |

## 修改清单

### 1. `args_.py` — 新增控制参数

- 新增 `--target-fps` 参数，默认值 `120`，控制目标帧率上限
- 新增 `--idle-sleep` 参数，默认值 `0.006`（预留，用于无目标检测时的额外休眠）

```python
args.add_argument("--target-fps", type=int, default=120, help="目标帧率限制")
args.add_argument("--idle-sleep", type=float, default=0.006, help="空闲帧(无目标)额外休眠时间(秒)")
```

### 2. `ortinference.py` — 降低 ONNX 线程开销

```python
# 修改前
options.inter_op_num_threads = 8
options.intra_op_num_threads = cpu_num_thread  # = 2

# 修改后
options.inter_op_num_threads = 2          # 降低线程数减少CPU占用(原8)
options.intra_op_num_threads = 1          # 小模型单线程足够
options.enable_mem_pattern = False        # 关闭内存模式复用，减少CPU维护开销
options.add_session_config_entry('session.intra_op.allow_spinning', '0')  # 禁用自旋等待
```

**原理**:
- `inter_op_num_threads`: 控制跨算子并行执行线程数，160×160 小模型算子少，2 线程足够
- `intra_op_num_threads`: 控制单个算子内部并行线程数，小模型 1 线程即可
- `enable_mem_pattern`: 关闭可减少内存分配/释放的 CPU 开销
- `allow_spinning`: 禁用自旋等待，避免线程在等待 GPU 时 CPU 空转

### 3. `ortmain.py` — FPS 帧率限帧器

主循环末尾新增帧率控制逻辑：

```python
target_fps = args.target_fps
frame_period = 1.0 / target_fps  # 120 FPS = 8.33ms/帧

while Listen == True and model_args.signal == True:
    time_shot = time.perf_counter()
    img = take_shots(args)
    
    # ... 推理 + 处理 + 显示 ...
    
    # FPS 帧率限帧器
    elapsed = time.perf_counter() - time_shot
    sleep_time = frame_period - elapsed
    if sleep_time > 0.002:        # >2ms 使用 time.sleep
        time.sleep(sleep_time - 0.0005)
    elif sleep_time > 0:
        pass                       # <2ms 由 cv2.waitKey(1) 自然限帧
```

**原理**:
- 每帧结束时计算从截图到完成的总耗时
- 若不足 8.33ms（120 FPS 预算），休眠补足
- 短于 2ms 的缺口不额外休眠，利用 `cv2.waitKey(1)` 自然延迟

## 优化效果

| 指标 | 优化前 | 优化后 |
|------|--------|--------|
| F2/Assassin 帧率 | ~200 FPS | ~120 FPS |
| ONNX 总线程数 | 8 + 2 = 10 | 2 + 1 = 3 |
| 线程自旋等待 | 开启 | 关闭 |
| 无目标检测时行为 | 全速空转循环 | 帧率限帧器自动休眠 |

---

> **日期**: 2026-05-01  
> **优化目标**: F2 开启后 CPU 占用间歇性 10%+ 脉冲，然后突然掉到 0

## 问题诊断 (第二批次)

| 指标 | 现象 | 根因 |
|------|------|------|
| F2 模式 CPU 脉冲 | 偶尔 10%+ → 0% | `print()` 同步 I/O 阻塞在检测热路径 |
| F2 逐帧磁盘 I/O | 每检测帧写磁盘 | `os.makedirs()` 每帧调用 |
| F3 模式 CPU 脉冲 | 导弹追踪时打印 | `role_control.py` 多个 `print()` 在热路径 |
| Aim 模式 CPU 脉冲 | PID 计算时打印 | `PID.py` `print(move_dis)` 每帧输出 |
| Win32 API 过度调用 | 每帧 `FindWindowW` | 未复用已有 `preview_hwnd` 句柄 |

## 修改清单 (第二批次)

### 1. `ortmain.py` — print() 静默 + 目录创建外移 + 句柄复用

```python
# ── print() 改为 verbose 守卫 (默认关闭) ──
if model_args.verbose:
    print('asss ' + str(asconf))          # 每检测帧静默
    print("avg conf: " + str(avg_conf))   # 每10帧静默

# ── os.makedirs() 移出逐帧循环 ──
# 版本同步块中一次性创建，而非每帧检测时调用
if model_args._version != _cached_version:
    ...
    if imwrite_path changed:
        os.makedirs(imwrite_path, exist_ok=True)   # 仅一次

# ── 复用 preview_hwnd 替代每帧 FindWindowW ──
if args.top_most:
    windll.user32.SetWindowPos(preview_hwnd, HWND(-1), ...)  # 直接复用
```

### 2. `utils/PID.py` — 移除热路径 print()

```python
# 移除: print(move_dis)          # ~每帧调用
# 移除: print("reset")           # PID 重置时
```

### 3. `utils/role_control.py` — 移除热路径 print()

```python
# 移除: print("bbox_center", ...)
# 移除: print("x_offset", ...)
# 移除: print("y_offset", ...)
# 移除: print("first y move: ", ...)
# 移除: print("y_move_all", ...)
# 移除: print("return y move", ...)
```

### 4. `args_.py` + `app.py` — 新增 verbose 开关

```python
# ModelArgs
self.verbose = False    # 默认关闭，打开后恢复 print() 调试输出

# GUI: 推理参数区新增"调试输出" toggle 按钮
```

## 原理

- **`print()` 是同步阻塞 I/O**: 每次调用将数据写入 stdout 缓冲区，频繁输出时触发系统调用 `write()`，CPU 占用显著上升。目标消失时打印停止，CPU 骤降至 0，形成明显的"脉冲"模式。
- **`os.makedirs()` 是文件系统系统调用**: 即使 `exist_ok=True`，仍需要内核态路径查找和权限检查，不应放在逐帧循环中。
- **`FindWindowW()` 遍历窗口列表**: Win32 API 枚举所有顶层窗口进行名称匹配，每帧调用浪费 CPU。应在初始化时获取并缓存句柄。

## 调优建议

若 120 FPS 下 CPU 占用仍偏高，可进一步调整：
- 降低 `--target-fps` 至 `90` 或 `60`
- 启用 `--idle-sleep` 在无目标帧额外休眠
- 将 `inter_op_num_threads` 进一步降至 `1`
