import threading

import win32api
import win32con
import time
import random
from utils.mouse_v import LeftClick, LeftRelease
from utils.SendInput import Mouse
import cv2


def assassinate():
    # boxes = boxes[boxes[:].cls == args.assassin_index]
    # print(boxes)
    # print("pressed")

    start = time.perf_counter_ns()
    # win32api.mouse_event(win32con.MOUSEEVENTF_LEFTDOWN, 0, 0)
    Mouse.leftDown()
    time.sleep(random.uniform(0.007, 0.01))
    Mouse.leftUp()
    # win32api.mouse_event(win32con.MOUSEEVENTF_LEFTUP, 0, 0)
    end = time.perf_counter_ns() - start
    # print(end/1_000_000)
    # time.sleep(random.uniform(0.06, 0.07))
    time.sleep(random.uniform(0.035, 0.038))
    
    

def assassin_in_new_thread():
    # 创建并启动一个新线程来执行click_mouse函数
    thread = threading.Thread(target=assassinate())
    thread.start()

# if __name__ == "__main__":
#     from time import sleep
#     from time import perf_counter_ns as t
#     # MoveR_.useGhub(True)
#
#     # Event_start = t()
#     # for _ in range(10_000):
#     #     MoveMouse(-100, 0)
#     #     MoveMouse(0, 100)
#     #     MoveMouse(100, 0)
#     #     MoveMouse(0, -100)
#     # Event_end = t()
#     #
#     #
#     # Event = round(((Event_end - Event_start) / 1_000_000) / 10_000 / 4, 6)
#     # print(f'Event单次调用: {Event}ms')
#
#     # Event_start = t()
#     # for _ in range(10_00):
#     #     LeftClick()
#     #     LeftRelease()
#     # Event_end = t()
#     # click = (Event_end - Event_start) / 1_000_000 /10_00
#     # print(f'click单次调用: {click}ms')
#     assassin_in_new_thread()
#     assassinate()