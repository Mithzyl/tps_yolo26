import cv2
import numpy as np

import cv2
import numpy as np


def detect_color_and_shape(frame):
    # 将BGR图像转换为HSV图像
    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)

    # 定义要检测的颜色范围
    lower_red = np.array([0, 100, 100])
    upper_red = np.array([10, 255, 255])
    lower_blue = np.array([110, 50, 50])
    upper_blue = np.array([130, 255, 255])

    # 根据颜色范围创建掩码
    mask_red = cv2.inRange(hsv, lower_red, upper_red)
    mask_blue = cv2.inRange(hsv, lower_blue, upper_blue)

    # 在原始图像中根据掩码找到红色和蓝色物体的轮廓
    contours_red, _ = cv2.findContours(mask_red, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    contours_blue, _ = cv2.findContours(mask_blue, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    # 遍历轮廓并确定形状
    for contour in contours_red:
        area = cv2.contourArea(contour)
        print(area)
        if area > 10 and area < 100:  # 过滤掉太小的噪声
            perimeter = cv2.arcLength(contour, True)
            approx = cv2.approxPolyDP(contour, 0.04 * perimeter, True)
            if len(approx) == 4:
                x, y, w, h = cv2.boundingRect(contour)
                cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 0, 255), 2)  # 在红色物体周围绘制矩形

    # for contour in contours_blue:
    #     area = cv2.contourArea(contour)
    #     if area > 1000:  # 过滤掉太小的噪声
    #         perimeter = cv2.arcLength(contour, True)
    #         approx = cv2.approxPolyDP(contour, 0.04 * perimeter, True)
    #         if len(approx) > 6:
    #             (x, y), radius = cv2.minEnclosingCircle(contour)
    #             center = (int(x), int(y))
    #             radius = int(radius)
    #             cv2.circle(frame, center, radius, (255, 0, 0), 2)  # 在蓝色物体周围绘制圆形

    return frame


# if __name__ == "__main__":
#     # 打开摄像头
#     cap = cv2.VideoCapture(0)
#
#     while True:
#         ret, frame = cap.read()
#         if not ret:
#             break
#
#         frame = cv2.flip(frame, 1)  # 水平翻转镜像
#
#         # 检测颜色和形状
#         output_frame = detect_color_and_shape(frame)
#
#         # 显示结果
#         cv2.imshow('Color and Shape Detection', output_frame)
#
#         # 按 'q' 键退出
#         if cv2.waitKey(1) & 0xFF == ord('q'):
#             break
#
#     # 释放摄像头并关闭所有窗口
#     cap.release()
#     cv2.destroyAllWindows()

if __name__ == "__main__":
    img = cv2.imread(r"G:\BaiduNetdiskDownload\custom_dataset\tps-assassin2\train\images\nTK2y4gx.jpg")

    output_frame = detect_color_and_shape(img)

    # 显示结果
    cv2.imshow('Color and Shape Detection', output_frame)

    cv2.waitKey(0)
    cv2.destroyAllWindows()