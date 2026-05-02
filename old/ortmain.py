import argparse
import os
import random
import threading
from ctypes import windll
from ctypes.wintypes import HWND

import win32con

from screenshots import *
import time
from pynput import mouse, keyboard
from MyListener import listen_key, listen_mouse, get_S_L, Move_Mouse, get_nearest_target_distance, Mouse_redirection, \
    PID
from args_ import arg_init, ModelArgs
from ortinference import infer
from threading import Thread
from Model.assassin import assassinate
from utils.PID import pid
from utils.mouse_v import LeftClick, LeftRelease, MoveMouse
from utils.role_control import track_missile, get_track_mark_coords
from get_pos import get_target_type, get_enemy
import numpy as np
import cv2
import string

global Start_detection, Listen


# Start listen the right mouse button and the esc
def listeners(model_args):
    key_listener = keyboard.Listener(on_press=lambda key: listen_key(key, model_args))
    key_listener.start()

    mouse_listener = mouse.Listener(on_click=listen_mouse)
    mouse_listener.start()
    print("listener start")
    key_listener.join()


def detect(model_args, pid):
    from predict import predict_init
    # create a arg set
    Listen = True
    count = 0
    interval = 0.03

    args = argparse.ArgumentParser()
    args = arg_init(args)
    print("Initialize inference class")
    ort = infer(args.model_dir + args.onnxmodel, args.conf, 2, True)
    as_ort = infer(args.model_dir + args.asmodel, args.asconf, 2, True)
    missile_ort = infer(args.model_dir + args.msmodel, args.msconf, 2, True)
    # pid = pid(args.sensitivity, args.Kp, args.Ki, args.Kd)

    # as evaluation
    min_conf = np.inf
    max_conf = 0
    avg_conf = 0
    as_count = 10

    # image sharpening matrix
    contour_kernel = np.array([[0, 1, 0], [1, -3.9, 1], [0, 1, 0]], np.float32)
    sharpening_kernel = np.array([[0, -1, 0], [-1, 5, -1], [0, -1, 0]], np.float32)

    # 始终创建预览窗口 (开关由 model_args.show_window 实时控制)
    cv2.namedWindow('tps-detect', 0)
    cv2.resizeWindow('tps-detect', int(1920 * args.resize_window), int(1080 * args.resize_window))
    preview_hwnd = windll.user32.FindWindowW(None, 'tps-detect')
    if args.top_most:
        windll.user32.SetWindowPos(preview_hwnd, HWND(-1), 0, 0, 0, 0, 0x0001 | 0x0002)

    process1 = Thread(
        target=listeners,
        args=(model_args,),
    )
    process1.start()

    # Mouse_mover = Thread(target=Move_Mouse, args=(args,), name="Mouse_mover")
    # Mouse_mover.start()
    shot_init(args)
    print(args.model[-5:])
    if args.model[-3:] == ".pt" or args.model[-5:] == ".onnx":
        predict_init(args)
    else:
        from trt import predict_init

        predict_init(args)
    print("Main start")
    time_start = time.time()
    _cached_version = -1          # 版本号缓存，避免每帧不必要的同步
    _win_visible = True           # 预览窗口显隐缓存
    _cached_imw_aim = ""          # Aim 路径缓存
    _cached_imw_assassin = ""     # Assassin 路径缓存
    _cached_imw_missile = ""      # Missile 路径缓存
    while Listen == True and model_args.signal == True:

        # 预览窗口实时显隐 (仅切换时调用一次)
        if model_args.show_window != _win_visible:
            _win_visible = model_args.show_window
            if _win_visible:
                windll.user32.ShowWindow(preview_hwnd, 5)   # SW_SHOW
            else:
                windll.user32.ShowWindow(preview_hwnd, 0)   # SW_HIDE

        # 仅在热更新参数变更时同步 (版本号比对)
        if model_args._version != _cached_version:
            _cached_version = model_args._version
            frame_period = 1.0 / model_args.target_fps
            ort.update_conf(model_args.conf)
            as_ort.update_conf(model_args.asconf)
            missile_ort.update_conf(model_args.msconf)
            # imwrite 路径变更时一次性创建目录 (避免每帧 os.makedirs)
            if model_args.imwrite_enable:
                if model_args.imwrite_path_aim \
                        and model_args.imwrite_path_aim != _cached_imw_aim:
                    _cached_imw_aim = model_args.imwrite_path_aim
                    os.makedirs(model_args.imwrite_path_aim, exist_ok=True)
                if model_args.imwrite_path_assassin \
                        and model_args.imwrite_path_assassin != _cached_imw_assassin:
                    _cached_imw_assassin = model_args.imwrite_path_assassin
                    os.makedirs(model_args.imwrite_path_assassin, exist_ok=True)
                if model_args.imwrite_path_missile \
                        and model_args.imwrite_path_missile != _cached_imw_missile:
                    _cached_imw_missile = model_args.imwrite_path_missile
                    os.makedirs(model_args.imwrite_path_missile, exist_ok=True)

        Start_detection, Listen = get_S_L()
        # take a screenshot
        time_shot = time.perf_counter()
        img = take_shots(args)
        # print("shots time: ", time.time() - time_shot)
        # # predict the image

        time.sleep(model_args.wait)
        time_start_predict = time.perf_counter()

        # inference
        # img = np.uint8(np.clip((cv2.add(1*img,29)), 0, 255))
        # img = np.uint8(np.clip((cv2.add(1.07*img,0)), 0, 255))

        # Gaussian blur
        # o_img = img
        # img = cv2.GaussianBlur(img, (0, 0), 5)
        # img = cv2.addWeighted(o_img, 1.5, img, -0.5, 0)

        # img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        # img = cv2.resize(img, (160, 160), fx=0.5, fy=0.5)
        # img = cv2.filter2D(img, -1, kernel=sharpening_kernel)

        save_img = img

        if model_args.aim:
            img = cv2.resize(img, (320, 320), interpolation=cv2.INTER_AREA)
            result = ort.infer(img)
            
        elif model_args.assassin:

            img = cv2.resize(img, (160, 160), interpolation=cv2.INTER_AREA)
            # time_start_predict = time.perf_counter()
            result = as_ort.infer(img)
            # time_finish_infer = time.perf_counter() - time_start_predict
            # print(f'infer time: {time_finish_infer * 1000:.6f}')

        elif model_args.missile_track:
            # img = cv2.resize(img, (192, 192), fx=0.5, fy=0.5)
            # img = cv2.filter2D(img, -1, kernel=sharpening_kernel)
            result = missile_ort.infer(img)
        else:
            result = np.empty((0, 6))
            time.sleep(0.03)
        time_finish_infer = time.perf_counter() - time_start_predict
        # print(f'infer time: {time_finish_infer*1000:.6f}')

        # predict_res = predict(args, img)
        # boxes = predict_res.boxes
        # boxes = boxes[boxes[:].cls == args.target_index].cpu().xyxy.numpy()
        # print(result)
        # print(model_args.move_steps)
        if len(result) > 0:

            for x1, y1, x2, y2, conf, cls in result:
                # print(str(cls))

                if model_args.assassin and cls == args.assassin_index:
                    assassinate()
                    click_interval=random.uniform(0.018, 0.02)
                    time.sleep(click_interval)
                    assassinate()

                    # 自监督训练: Assassin 模式截图 (160×160 图标)
                    imw_path = model_args.imwrite_path_assassin
                    if model_args.imwrite_enable and imw_path:
                        value = ''.join(random.sample(string.ascii_letters + string.digits, 8))
                        file_name = value + '.jpg'
                        cv2.imwrite(os.path.join(imw_path, file_name), save_img)

                    asconf = conf
                    if model_args.verbose:
                        print('asss ' + str(asconf))
                    if asconf > max_conf:
                        max_conf = asconf
                    if asconf < min_conf:
                        min_conf = asconf
                    if count % 10 == 0:
                        if count != 0:
                            avg_conf /= count
                        if model_args.verbose:
                            print("avg conf: " + str(avg_conf))
                            print("max conf: " + str(max_conf))
                            print("min conf: " + str(min_conf))
                    count += 1
                    avg_conf += asconf
                    
                    # time.sleep(random.uniform(0.03, 0.04))

                # missile track detection
                if model_args.missile_track and cls == args.missile_track_index:

                    # 2. 坐标映射 获取偏移量
                    crop_size = [320, 320]
                    x_offset, y_offset = get_track_mark_coords(x1, y1, x2, y2, crop_size)
                    # 3. 移动发射
                    track_missile(model_args, x_offset, y_offset)
                    
                    # 自监督训练: Missile 模式截图 (原始分辨率 追踪标记)
                    imw_path = model_args.imwrite_path_missile
                    if model_args.imwrite_enable and imw_path:
                        value = ''.join(random.sample(string.ascii_letters + string.digits, 8))
                        file_name = value + '.jpg'
                        cv2.imwrite(os.path.join(imw_path, file_name), save_img)

                    time.sleep(random.uniform(0.008, 0.01))

                    # print("track conf: " + str(conf))

                # aim detection — 保存截图
                if model_args.aim and cls == args.target_index:
                    imw_path = model_args.imwrite_path_aim
                    if model_args.imwrite_enable and imw_path:
                        value = ''.join(random.sample(string.ascii_letters + string.digits, 8))
                        file_name = value + '.jpg'
                        cv2.imwrite(os.path.join(imw_path, file_name), save_img)

                if model_args.show_window:
                    if cls == args.target_index:
                        color = (0, 0, 255)
                        text = 'target ' + str(conf)
                    else:
                        color = (0, 255, 0)
                        text = str(cls)
                    if cls == args.assassin_index:
                        color = (0, 0, 255)
                        text = 'assassin'

                    if cls == args.missile_track_index:
                        color = (0, 0, 255)
                        text = 'track'
                    

                    # color = (0, 0, 255)
                    # text = str(cls) + str(conf)
                    cv2.rectangle(img, (int(x1), int(y1)), (int(x2), int(y2)),
                                  color, 1)
                    cv2.putText(img, text, (int(x1), int(y1)),
                                cv2.FONT_HERSHEY_COMPLEX,
                                0.6, color, 1)

            # if model_args.aim:
            #     target = get_enemy(result)
            #     if Start_detection:
            #         # print(boxes)
            #         # get target which is not teammate
            #         # target, _ = get_target_type(result, args.target_index)
            #         target = get_enemy(result)

                    # Mouse_redirection(target, args, interval)
                    # x, y = get_nearest_target_distance(target, 320, 320, 2)
                    # # move = PID(args, np.array([x, y]))
                    # Move_Mouse(args, pid)
                    # time.sleep(0.002)
                    # MoveMouse(x, y)

                    # win32api.SetCursorPos((x, y))
                # else:
                #     pid.reset()
                # print("reset pid to 0")


            

        t1 = time.perf_counter() - time_shot
        # print(f'fps: {1/t1:.2f}')

        if model_args.show_window:
            if args.top_most:
                windll.user32.SetWindowPos(preview_hwnd, HWND(-1), 0, 0, 0, 0, 0x0001 | 0x0002)
            # annotated_frame = predict_res.plot()
            # cv2.putText(annotated_frame, f'fps: {1 / t1:.2f}', (10, 30),
            #             cv2.FONT_HERSHEY_SIMPLEX, 1,
            #             (255, 0, 0), 2)
            cv2.putText(img, f'fps: {1 / t1:.2f}', (10, 30),
                        cv2.FONT_HERSHEY_SIMPLEX, 1,
                        (255, 0, 0), 2)
            cv2.imshow("tps-detect", img)
            cv2.waitKey(1)
        else:
            # 预览关闭: 保持 OpenCV 事件循环
            cv2.waitKey(1)

        # FPS 帧率限帧器: 将帧率限制在 target_fps
        elapsed = time.perf_counter() - time_shot
        sleep_time = frame_period - elapsed
        if sleep_time > 0.002:  # > 2ms 使用 time.sleep
            time.sleep(sleep_time - 0.0005)
        elif sleep_time > 0:
            pass  # 短于2ms不做额外休眠，让cv2.waitKey自然限制

    print("detection over")
    del ort
    del as_ort
    destory_camera()


if __name__ == "__main__":
    model_args = ModelArgs()
    detect(model_args)
    print("main stop")
