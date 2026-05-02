from pynput import mouse, keyboard
from get_pos import get_nearest_target_distance, get_target_type
import numpy as np
import pyautogui
from utils.PID import pid
import time
import win32api
import win32con
import win32gui
import win32print
import random
from utils.SendInput import Mouse

Start_detection = False
old_status = False
Listen = True
width = 0
interval = 0.01
screen_size = np.array([win32api.GetSystemMetrics(0), win32api.GetSystemMetrics(1)])
screen_center = np.array(screen_size, dtype=int) // 2
screen_center[1] -= (screen_center[1] * 0.08)
destination = screen_center
last = destination
backforce = 0
hDC = win32gui.GetDC(0)
scale = win32print.GetDeviceCaps(hDC, win32con.LOGPIXELSX) / 96
MOUSE_Y_OFFSET = 0.05

# gun control
# Shenghen monkey
global gun_control
global fire


def get_S_L():
    global Start_detection
    global Listen
    return Start_detection, Listen


# if the esc is clicked, return True
def listen_key(key, model_args):
    if key == keyboard.Key.home:
        global Start_detection
        global Listen
        Listen = False
        Start_detection = False
        print("Stop listening")
        return False
    if key == keyboard.Key.end:
        Start_detection = not Start_detection
        print("Start detection: ", Start_detection)

    if key == keyboard.Key.f1:
        model_args.aim = not model_args.aim
        if model_args.assassin == True:
            model_args.assassin = not model_args.assassin
        print(model_args.aim)

    if key == keyboard.Key.f2:
        model_args.assassin = not model_args.assassin
        if model_args.aim == True:
            model_args.aim = not model_args.aim
        print(model_args.assassin)

    if key == keyboard.Key.f3:
        model_args.missile_track = not model_args.missile_track
        print("导弹追踪: " + str(model_args.missile_track))


# if the right mouse is clicked, return True
def listen_mouse(x, y, button, pressed):
    global Start_detection, old_status, backforce, gun_control, fire
    if button == mouse.Button.right:
        # test for weapon control
        # if gun_control:
        #     if pressed: 
        #         Mouse.leftDown()
        #         time.sleep(random.uniform(0.002, 0.003))
        #         Mouse.leftUp()
        #     else:
        #         fire = False
        # else: 
        if pressed:
            # Start_detection = not Start_detection
            Start_detection = True
            # print("Start detection: ", Start_detection)
        else:
            Start_detection = False
            # print("Start detection: ", Start_detection)
    if button == mouse.Button.left:
        if pressed:
            # old_status = Start_detection
            Start_detection = True
            backforce = 3
            # print("Start detection: ", Start_detection)
        if not pressed:
            # Start_detection = old_status
            Start_detection = False
            backforce = 0
            # print("Start detection: ", Start_detection)


def speed_func(x, speed, smooth):
    global width
    return max(x / smooth / speed, width / 3)


pre_error = intergral = np.array([0., 0.])


def PID(args, error):
    global pre_error, intergral, backforce
    intergral += error
    derivative = error - pre_error
    pre_error = error
    output = args.Kp * error + args.Ki * intergral + args.Kd * derivative
    output[1] += backforce
    pre_error = error
    return output.astype(int)


def Move_Mouse(args, pid):
    global screen_size, screen_center, last
    # while Listen:
    global destination, width, interval, pre_error, intergral, fire

    if Start_detection:
        # pos = np.array(win32api.GetCursorPos(),dtype=int)
        pos = np.array(screen_size / 2)
        pos[1] += (pos[1] * MOUSE_Y_OFFSET)

        # print("pos: ")
        # print(pos)
        mouse_vector = (destination - pos)
        norm = np.linalg.norm(mouse_vector)
        if args.pid:
            if destination is not None:
                if (destination[0] == -1 and destination[1] == -1):
                    if last[0] == -1:
                        pre_error = intergral = np.array([0., 0.])
                        mouse_vector = np.array([0, 0])
                        return
                    else:
                        mouse_vector = np.array([0, 0])
                # print("mouse_vec")
                # print(mouse_vector)
                # move=PID(args, mouse_vector)
                move, dis = pid.cmd_pid(mouse_vector)
                # time.sleep(random.uniform(0.01, 0.015))
                # print("move")
                # print(move)
                win32api.mouse_event(win32con.MOUSEEVENTF_MOVE, int(move[0]), int(move[1]))
                # time.sleep(0.0015)

                return
        # if destination not in region
        if norm <= 2 or (destination[0] == screen_center[0] and destination[1] == screen_center[1]): return
        if norm <= width * 2 / 3:
            win32api.mouse_event(win32con.MOUSEEVENTF_MOVE, int(mouse_vector[0] / 2), int(mouse_vector[1] / 2))
            return
        des = mouse_vector / args.smooth
        for i in range(int(args.smooth)):
            win32api.mouse_event(win32con.MOUSEEVENTF_MOVE, int(des[0]), int(des[1]))
            time.sleep(0.01 / args.smooth)
        delay_time = 2.4 / float(args.game_fps)
        time.sleep(delay_time)
    else:
        pre_error = intergral = np.array([0., 0.])


# redirect the mouse closer to the nearest box center
def Mouse_redirection(boxes, args, tpf):
    global destination, width, interval, screen_size, screen_center, last
    if boxes.shape[0] == 0:
        last = destination
        destination = np.array([-1, -1])
        return
    interval = tpf
    pos = np.array(win32api.GetCursorPos(), dtype=int)

    # Get the center of the boxes
    boxes_center = (
            (boxes[:, :2] + boxes[:, 2:]) / 2
    )
    boxes_center[:, 1] = (
            boxes[:, 1] * 0.6 + boxes[:, 3] * 0.4
    )
    # Map the box from the image coordinate to the screen coordinate
    screen_center = screen_size / 2
    start_point = screen_center - screen_size[1] * args.crop_size / 2
    # start_point = screen_center- args.crop_size / 2
    start_point = list(map(int, start_point))
    # print(screen_center)
    print("start point: ")
    print(start_point)
    boxes_center[:, 0] = boxes_center[:, 0] + start_point[0]
    boxes_center[:, 1] = boxes_center[:, 1] + start_point[1]
    print("box: ")
    print(boxes_center)

    # Find the nearest box center
    dis = np.linalg.norm(boxes_center - pos, axis=-1)
    min_index = np.argmin(dis)
    width = boxes[min_index, 2] - boxes[min_index, 0]
    last = destination
    destination = boxes_center[np.argmin(dis)].astype(int)
    # print(pos)
    print(destination)

    # mouse_instance.position = tuple(boxes_center[np.argmin(dis)])


def get_nearest_target_distance(
        list_of_result: np.ndarray,
        inputsizeX: int,
        inputsizeY: int,
        yaw: int) -> tuple[float, float]:
    global destination, last
    # print(screen_center)

    start_point = screen_center

    if list_of_result.shape[0] == 0:
        destination = None
        destination = np.array([-1, -1])

        return None, None

    elif list_of_result.shape[0] == 1:
        t = list_of_result[0]
        x_di = (t[0] + t[2]) / 2 - (inputsizeX / 2)
        # y_di = ((((t[3] - t[1]) / 100) * yaw) + t[1]) - (inputsizeY / 2)
        y_di = (t[1] + (t[3] - t[1]) * 0.5) - (inputsizeY / 2)
        # return x_di, y_di

    else:
        distances = np.sqrt(np.square((list_of_result[:, 0] + list_of_result[:, 2]) / 2 - (inputsizeX / 2)) +
                            np.square((list_of_result[:, 1] + list_of_result[:, 3]) / 2 - (inputsizeY / 2)))

        min_index = np.argmin(distances)
        t = list_of_result[min_index]

        x_di = (t[0] + t[2]) / 2 - (inputsizeX / 2)
        # y_di = ((((t[3] - t[1]) / 100) * yaw) + t[1]) - (inputsizeY / 2)
        # y_di = (t[1] + (t[3] - t[1]) * 0.1) - (inputsizeY / 2)
        y_di = (t[1] + (t[3] - t[1]) * 0.5) - (inputsizeY / 2)
    y_di_test = (t[1] + (t[3] - t[1]) * 0.5)

    # return x_di, y_di
    # print(list_of_result)
    # print("y_di")
    # print(inputsizeY/2)
    # print(t[3])
    # print(t[3] - inputsizeY/2)
    # print(y_di)
    # print("distance")
    x_start = x_di + start_point[0]
    y_start = y_di + start_point[1]
    destination = x_start, y_start

    # print("start: ", str([start_point[0], start_point[1]]))
    # print("destination: ", str([x_start, y_start]))
    # return int(x_start), int(y_start)
    return int(x_di), int(y_di)
