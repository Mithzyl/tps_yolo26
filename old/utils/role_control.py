import threading

import numpy as np
import win32api
import win32con
import time
import random
from random import choice
from utils.mouse_v import LeftClick, LeftRelease
from utils.SendInput import Mouse
import cv2

MOUSE_Y_OFFSET = 0.05

def assassinate():
    # boxes = boxes[boxes[:].cls == args.assassin_index]
    # print(boxes)
    # print("pressed")

    start = time.perf_counter_ns()
    # win32api.mouse_event(win32con.MOUSEEVENTF_LEFTDOWN, 0, 0)
    Mouse.leftDown()
    time.sleep(random.uniform(0.003, 0.006))
    Mouse.leftUp()
    # win32api.mouse_event(win32con.MOUSEEVENTF_LEFTUP, 0, 0)
    end = time.perf_counter_ns() - start
    # print(end/1_000_000)
    # time.sleep(random.uniform(0.06, 0.07))
    # time.sleep(random.uniform(0.035, 0.048))
    time.sleep(random.uniform(0.01, 0.016))


def get_track_mark_coords(x1, y1, x2, y2, crop_size):
    # 1. 准星坐标
    # screen_size = np.array([win32api.GetSystemMetrics(0), win32api.GetSystemMetrics(1)])
    # mouse_pos = np.array(screen_size / 2)
    # mouse_pos += mouse_pos[1] * MOUSE_Y_OFFSET
    mouse_pos = np.array(crop_size) / 2
    mouse_pos[1] += mouse_pos[1] * MOUSE_Y_OFFSET

    # box 中心坐标 映射
    bbox_center = [(x1 + x2) / 2, (y1 + y2) / 2]

    # 准星-box
    x_offset = bbox_center[0] - mouse_pos[0]
    y_offset = bbox_center[1] - mouse_pos[1]

    return x_offset, y_offset
    
    
def track_missile(args, x_offset, y_offset):
    x = 10 # 10

    y = x**2 * 0.2
    x_move = (x_offset / args.move_steps)

    if x_move < 0 and x_move > -1:
        x_move = -1
    if x_move > 0 and x_move < 1:
        x_move = 1
    x_move_all = x_move * args.move_steps # 总x偏移量

    y_move = int((y * (1-args.first_move_ratio)) / args.move_steps)
    # print("y move1: " + str(y_move))
    if y_move == 0:
        y_move = 1
    # print("y move2: " + str(y_move))
    # print("x move: " + str(x_move))
    # print("x_move_all", x_move_all)
    first_y_move = int(y * args.first_move_ratio)
    y_move_all = first_y_move

    # 回正
    return_steps = args.move_steps
    return_y_move = first_y_move
    return_x_move = int((x_move_all / args.move_steps)) * -1
    return_move_sleep = random.uniform(0.025, 0.03) / return_steps

    track_start = time.perf_counter_ns()

    time.sleep(args.first_sleep)
    win32api.mouse_event(win32con.MOUSEEVENTF_MOVE, int(0), int(-first_y_move))
    time.sleep(args.first_sleep)

    # track_end = time.perf_counter_ns() - track_start
    # print(track_end/1_000_000)
    # track_start = time.perf_counter_ns()  

    # win32api.mouse_event(win32con.MOUSEEVENTF_MOVE, int(-x), int(-y))
    for i in range(0, args.move_steps):
        win32api.mouse_event(win32con.MOUSEEVENTF_MOVE, int(x_move), int(-(i ** 2 * 0.05)))
        y_move_all += int(i ** 2 * 0.05)
        time.sleep(args.move_sleep)

    # track_end = time.perf_counter_ns() - track_start
    # print(track_end/1_000_000)
    # track_start = time.perf_counter_ns()  

    Mouse.leftDown()
    time.sleep(0.035)
    Mouse.leftUp()
    time.sleep(0.025)

    # track_end = time.perf_counter_ns() - track_start
    # print(track_end/1_000_000)
    # track_start = time.perf_counter_ns()  

    # win32api.mouse_event(win32con.MOUSEEVENTF_MOVE, int(x), int(y))

    return_y_move = y_move_all / args.move_steps
    if return_y_move < 1:
        return_y_move = 1
    for i in range(0, return_steps):
        win32api.mouse_event(win32con.MOUSEEVENTF_MOVE, int(return_x_move), int(return_y_move))
        time.sleep(args.move_sleep)
    # win32api.mouse_event(win32con.MOUSEEVENTF_MOVE, int(0), int(first_y_move))

    # track_end = time.perf_counter_ns() - track_start
    # print(track_end/1_000_000)
    # track_start = time.perf_counter_ns()  

    time.sleep(0.03*args.move_steps)

    track_end = time.perf_counter_ns() - track_start
    # print(track_end/1_000_000)  
    