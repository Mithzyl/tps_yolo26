import time

import onnxruntime as ort
# import onnx
import numpy as np
import cv2
import torch
import torchvision
from ultralytics.utils.ops import xywh2xyxy


class infer:
    def __init__(self,
                 weights : bytes,
                 conf,
                 cpu_num_thread : int,
                 useYolov8 : bool) -> None:

        options = ort.SessionOptions()
        options.enable_profiling = False
        options.inter_op_num_threads = 2          # 降低线程数减少CPU占用(原8)
        options.intra_op_num_threads = 1          # 小模型单线程足够(原cpu_num_thread)
        options.execution_mode = ort.ExecutionMode.ORT_SEQUENTIAL
        options.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
        options.enable_mem_pattern = False        # 关闭内存模式复用，减少CPU维护开销
        options.add_session_config_entry('session.intra_op.allow_spinning', '0')  # 禁用自旋等待
        print(ort.get_available_providers())
        providers = ['DmlExecutionProvider', 'CUDAExecutionProvider']
        if 'CUDAExecutionProvider' in ort.get_available_providers():
            print("Using graphics execution provider")
            self.session = ort.InferenceSession(
                # weights.SerializeToString(),
                weights,
                providers = [
                             ('DmlExecutionProvider')], # 'CUDAExecutionProvider'
                sess_options = options)
        else:
            self.session = ort.InferenceSession(
                weights,
                # weights.SerializeToString(),
                providers = ['DmlExecutionProvider'],
                sess_options = options)

        self.input_name = self.session.get_inputs()[0].name
        self.output_name = self.session.get_outputs()[0].name
        self.conf = conf

        self.useYolov8 = useYolov8 # 是否进行nms前处理以适应yolov8的输出形式

    def update_conf(self, conf: float):
        """运行时动态更新置信度阈值，无需重启"""
        self.conf = conf

    def det(self,img : np.ndarray, comf : float, sigma : float, iou : float):
        """集合推理方法"""
        img = self.preprocess(img)
        result = self.soft_Non_maximum_suppression(img, comf, sigma, iou)
        return result

    def infer(self, img: np.ndarray):
        img = self.preprocess(img)
        img = self.session.run(
            [self.output_name],
            {self.input_name: img}
        )[0]

        result = self.soft_Non_maximum_suppression(img, self.conf, 0.9, 0.5)
        # result = self.non_max_suppression(img, 0.6, 0.25, 96)

        return result
    
    def preprocess(self, img : np.ndarray) -> np.ndarray:
        """输入前处理"""
        img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        # cv2.imshow("tps-detect", img)
        # cv2.waitKey(1)
        img = img.transpose(2, 0, 1)
        img = img.astype(dtype = np.float32) / 255.0
        img = np.expand_dims(img, axis=0)
        return img


    def soft_Non_maximum_suppression(self,
            infer_result : np.ndarray,  
            conf_thres : float, 
            sigma : float, 
            iou_thres : float) -> np.ndarray:
        """非极大值抑制"""
        pred = np.squeeze(infer_result)

        if self.useYolov8:
            pred = np.transpose(pred, (1, 0))
            pred_class = pred[..., 4:]
            pred_conf = np.max(pred_class, axis=-1)
            pred = np.insert(pred, 4, pred_conf, axis=-1)

        conf_mask = pred[..., 4] > conf_thres
        boxes = pred[conf_mask]
        scores = boxes[:, 4]
        classes = np.argmax(boxes[:, 5:], axis=-1)
        unique_classes = np.unique(classes)

        output = []
        for cls in unique_classes:
            cls_mask = classes == cls
            cls_boxes = boxes[cls_mask]
            cls_scores = scores[cls_mask]
            cls_boxes[:, 5] = cls

            cls_boxes[:, 0] -= cls_boxes[:, 2] / 2
            cls_boxes[:, 1] -= cls_boxes[:, 3] / 2
            cls_boxes[:, 2] += cls_boxes[:, 0]
            cls_boxes[:, 3] += cls_boxes[:, 1]

            order = cls_scores.argsort()[::-1]
            
            while order.size > 0:
                i = order[0]
                output.append(cls_boxes[i])


                w = np.maximum(0.0, 
                        (np.minimum(cls_boxes[i, 2], cls_boxes[order[1:], 2]) 
                        - np.maximum(cls_boxes[i, 0], cls_boxes[order[1:], 0])))
                
                h = np.maximum(0.0, 
                        np.minimum(cls_boxes[i, 3], cls_boxes[order[1:], 3]) 
                        - np.maximum(cls_boxes[i, 1], cls_boxes[order[1:], 1]))
                
                inter = w * h
                ovr = inter / ((cls_boxes[i, 2] - cls_boxes[i, 0]) * (cls_boxes[i, 3] - cls_boxes[i, 1]) 
                            +  (cls_boxes[order[1:], 2] - cls_boxes[order[1:], 0]) 
                            * (cls_boxes[order[1:], 3] - cls_boxes[order[1:], 1]) - inter)


                weight = np.exp(-(ovr ** 2) / sigma)
                cls_scores[order[1:]] *= weight
                inds = np.where(cls_scores[order[1:]] > iou_thres)[0]
                order = order[inds + 1]
        result = np.array(output)
        if output:
            if self.useYolov8:
                result = result[:, :6]
            else:
                result = result[:, :-1]
            return result
        else:
            return np.empty((0, 6))
        #
        #     return result
        # else:
        #     return np.empty((0, 6))
        # return result if output else np.empty((0, 6))
        # return result if output else None


def Get_Model_Input_Size(byte_model):
    """获取模型输入形状"""
    input_nodes = byte_model.graph.input
    for input_node in input_nodes:
        input_shape = input_node.type.tensor_type.shape.dim
        inputsizeX = [dim.dim_value for dim in input_shape][2]
        inputsizeY = [dim.dim_value for dim in input_shape][3]

    return inputsizeX, inputsizeY


def Load_Model(weight):
    """加载模型"""
    with open(weight, 'rb') as f:
        model_data = f.read()
    model_data = ort.load_model_from_string(model_data)
    return model_data
