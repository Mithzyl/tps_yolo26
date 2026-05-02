import argparse
from ctypes import windll
from ctypes.wintypes import HWND

from screenshots import *
import time
from pynput import mouse, keyboard
from MyListener import listen_key, listen_mouse, get_S_L, Mouse_redirection, Move_Mouse
from args_ import *
from threading import Thread
from Model.assassin import assassinate
import cv2

global Start_detection, Listen
# Start listen the right mouse button and the esc
def listeners():
    key_listener = keyboard.Listener(on_press=listen_key)
    key_listener.start()

    mouse_listener = mouse.Listener(on_click=listen_mouse)
    mouse_listener.start()
    print("listener start")
    key_listener.join()

count=0
interval=0.03
if __name__ == "__main__":
    # create a arg set
    Listen=True

    args = argparse.ArgumentParser()
    args = arg_init(args)
    print(args.assassin)

    if args.show_window:
        cv2.namedWindow('tps-detect', 0)
        cv2.resizeWindow('tps-detect', int(1920 * args.resize_window), int(1080 * args.resize_window))
        if args.top_most:
            hwnd = windll.user32.FindWindowW(None, 'tps-detect')
            windll.user32.SetWindowPos(hwnd, HWND(-1), 0, 0, 0, 0, 0x0001 | 0x0002)

    process1 = Thread(
        target=listeners,
        args=(),
    )
    process1.start()


    #Mouse_mover = Thread(target=Move_Mouse, args=(args,), name="Mouse_mover")
    #Mouse_mover.start()
    shot_init(args)
    print(args.model[-5:])
    if args.model[-3:]==".pt" or args.model[-5:]==".onnx":
        from predict import *
        predict_init(args)
    else:
        from trt import predict_trt, predict_init
        predict_init(args)
    print("Main start")
    time_start = time.time()
    while Listen:
        
        Start_detection, Listen = get_S_L()
        # take a screenshot
        time_shot=time.perf_counter()
        img=take_shots(args)
        # print("shots time: ", time.time() - time_shot)
        # # predict the image

        time.sleep(args.wait)
        if args.model[-3:]==".pt" or args.model[-5:]==".onnx":
            time_start_predict = time.time()
            predict_res = predict(args,img)

            # print(annotated_frame) 
            pred_boxes = predict_res.boxes
            if args.assassin and pred_boxes[pred_boxes[:].cls == args.assassin_index]:
                 assassinate()
            boxes = pred_boxes[pred_boxes[:].cls == args.target_index].cpu().xyxy.numpy()
            # print("shot+predict time: ", time.time() - time_start)
            
            # print(f'fps: {1/t1:.2f}')
        else:
            boxes = predict_trt(args,img)

        
            
        if args.aim:
            if Start_detection:
                #print(boxes)
                Mouse_redirection(boxes, args, interval)
                Move_Mouse(args)
        


        if args.show_window:
            annotated_frame = predict_res.plot()
            t1 = time.perf_counter() - time_shot
            cv2.putText(annotated_frame, f'fps: {1 / t1:.2f}', (10, 30),
                        cv2.FONT_HERSHEY_SIMPLEX, 1,
                        (255, 0, 0), 2)
            cv2.imshow("tps-detect", annotated_frame)
            cv2.waitKey(1)
        # t1 = time.perf_counter() - time_shot
        # print(f'fps: {1/t1:.2f}')

        # time_end_predict = time.time() - time_shot
        # print("fps: ", 1/time_end_predict)
        
        # print("total time: ", time.time() - time_start)
        # count+=1

        # if(count%100==0):        
        #     time_per_100frame = time.time() - time_start
        #     time_start = time.time()
        #     print("fps: ", count/time_per_100frame)
        #     interval=time_per_100frame/count
        #     print("interval: ",interval)
        #     count=0
        

    print("main over")
