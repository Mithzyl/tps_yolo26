import sys
sys.path.append('./dxshot.cp311-win_amd64.pyd')


import utils.dxshot as dxcam
from utils.cshot import DXCamera, DXcreate
# import dxcam
import win32api
import time
import cv2

camera=None
region = None
def shot_init(args):
    global region, camera
    # screen_size = win32api.GetSystemMetrics(0), win32api.GetSystemMetrics(1)
    
    # center=(screen_size[0]/2,screen_size[1]/2) # (960, 540)
    # region = (center[0]-screen_size[1]*1/2/2, center[1]-screen_size[1]*1/2/2,
    #             center[0]+screen_size[1]*1/2/2, center[1]+screen_size[1]*1/2/2)
    # region = tuple(map(int, region))
    # camera = dxcam.create(region=region, output_color='BGR')
    # print(dxcam.device_info())
    #camera.start(target_fps=args.game_fps)

    camera = DXcreate(320)
def take_shots(args):
    global region, camera
    # frame = camera.grab(region=region)
    # img=None
    # #img= camera.get_latest_frame()
    # while(img is None):
    #     img=camera.grab(region=region)
    # img=None
    # while(img is None):
    #     img=camera.grab(region=region)
    # return img

    # t0 = time.perf_counter()
    img = camera.grab()
    # t1 = time.perf_counter() - t0
    # t2 = time.perf_counter()
    # cv2.putText(img, f'ms: {(t1 * 1000):.2f}', (10, 30),
    #             cv2.FONT_HERSHEY_SIMPLEX, 1,
    #             (255, 0, 0), 2)
    # cv2.imshow('1', img)
    # cv2.waitKey(1)
    # print(f'截图耗时(ms): {(t1 * 1000):.5f}, OpenCv耗时(ms): {((time.perf_counter() - t2) * 1000):.5f}')

    return img

def destory_camera():
    global camera
    del camera
    camera = None
