import numpy as np
from utils.SendInput import Mouse
import time
import random
class pid(object):
    def __init__(self, exp_val, P: float, I: float, D: float):
        self.sensitivity = exp_val
        self.Kp = P / self.sensitivity
        self.Ki = I / self.sensitivity
        self.Kd = D / self.sensitivity
        self.mouse_sens = 1
        

        self.PIDOutput = [0.0, 0.0]
        self.SystemOutput = 0.0
        self.LastSystemOutput = 0.0

        self.Error = 0.0
        self.LastError = 0.0
        self.LastLastError = 0.0

    def cmd_pid(self, sub_s):
        # sub_s *= float(1/self.sensitivity)
        self.Error = sub_s - self.SystemOutput

        IncrementalValue = self.Kp * (self.Error - self.LastError) \
                           + self.Ki * self.Error + self.Kd * (self.Error - 2 * self.LastError + self.LastLastError)

        # self.PIDOutput += IncrementalValue
        self.PIDOutput[0] += IncrementalValue[0]
        self.PIDOutput[1] += IncrementalValue[1] * 0.6
        self.LastLastError = self.LastError
        self.LastError = self.Error
        move_dis = np.sqrt(np.square(self.PIDOutput[0]+self.PIDOutput[1]))
        # if move_dis < 20.0:
        #         Mouse.leftDown()
        #         time.sleep(random.uniform(0.001, 0.003))
        #         Mouse.leftUp()
        if move_dis >= 1000.0 / self.sensitivity:            
            self.reset()

        return self.PIDOutput, move_dis
    
    def reset(self):
        self.Error = 0.0
        self.LastError = 0.0
        self.LastLastError = 0.0
        self.PIDOutput = [0.0, 0.0]
        self.SystemOutput = 0.0
        self.LastSystemOutput = 0.0

    def update(self, mouse_sens, Kp, Ki, Kd):
        self.Kp = Kp / mouse_sens
        self.Ki = Ki / mouse_sens
        self.Kd = Kd / mouse_sens
        self.mouse_sens = mouse_sens

        self.PIDOutput = [0.0, 0.0]
        self.SystemOutput = 0.0
        self.LastSystemOutput = 0.0

        self.Error = 0.0
        self.LastError = 0.0
        self.LastLastError = 0.0

    def get_info(self):
        print(self.sensitivity)
        print(self.Kp)
        print(self.Ki)
        print(self.Kd)

    def set_p(self, p):
        self.Kp = p / self.mouse_sens
        print(self.Kp)

    def set_i(self, p):
        self.Ki = p / self.mouse_sens
        print(self.Ki)

    def set_d(self, p):
        self.Kd = p / self.mouse_sens
        print(self.Kd)
