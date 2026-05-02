import os
import random

class ModelArgs(object):
    def __init__(self):
        self.signal = True
        self.aim = False
        self.assassin = False
        self.missile_track = False
        self.gun_control = False

        # 灵敏度调整
        self.mouse_sens = 10
        self.Kp = 7.0
        self.Ki = 0.9
        self.Kd = 0.7

        # 推理参数 (实时可调)
        self.conf = 0.32          # Aim 模式置信度阈值
        self.asconf = 0.92        # Assassin 模式置信度阈值
        self.msconf = 0.93        # Missile 模式置信度阈值
        self.target_fps = 120     # 目标帧率上限
        self.wait = 0             # 帧间等待(秒)
        self.show_window = False  # 实时预览窗口开关 (默认关闭)

        # 导弹设置
        self.move_steps = 8
        self.random_list = [1, -1]
        self.first_move_ratio = 1 - 0.1*self.move_steps
        self.first_sleep = random.uniform(0.09, 0.1) / self.move_steps
        self.move_sleep = 0.01

        # 自监督训练数据保存
        self.imwrite_enable = False        # 是否保存检测截图到本地
        self.imwrite_path_aim = ""          # Aim 模式截图保存路径 (320×320, 人物检测)
        self.imwrite_path_assassin = ""     # Assassin 模式截图保存路径 (160×160, 图标检测)
        self.imwrite_path_missile = ""      # Missile 模式截图保存路径 (原始分辨率, 追踪标记检测)

        # 调试输出 (默认关闭以降低CPU开销)
        self.verbose = False           # 是否打印检测日志

        # 版本计数器: 热更新参数变更时+1, 检测线程仅在版本变化时同步
        self._version = 0

    def _mark_changed(self):
        """标记热更新参数已变更 (GUI 调用)"""
        self._version += 1

    def update(self, signal):
        self.signal = signal

    def set_move_steps(self, move_steps):
        self.move_steps = move_steps
        if (move_steps < 10):
            self.first_move_ratio = 1 - (0.1 * move_steps)
        else:
            self.first_move_ratio = 1 / move_steps
        print("Move steps: ", self.move_steps)
        print("move sleep: ", self.move_sleep)

    def set_first_move_ratio(self, first_move_ratio):
        self.first_move_ratio = first_move_ratio

def arg_init(args):
    dirpath = os.path.dirname(os.path.realpath(__file__))
    args.add_argument("--dir", type=str, default=dirpath, help="root dir path")
    args.add_argument(
        "--save_dir", type=str, default=dirpath + "/predict", help="save dir"
    )
    args.add_argument(
        "--model_dir", type=str, default=dirpath + "/Model", help="model dir"
    )
    args.add_argument("--model", type=str,
                      default="/as_s_2_25_320.pt", help="model path") # /as_s_2_25_320.pt
    args.add_argument("--onnxmodel", type=str,
                      default="/tps_mul_s.onnx", help="model path") # tps_v9t_6_21_160
    args.add_argument("--asmodel", type=str,
                      default="/as_v9t_7_12_160.onnx", help="model path") # as_s_2_25_320.onnx
    args.add_argument("--msmodel", type=str,
                      default="/missile_v9s_6_22_320.onnx", help="missile track model path") # as_s_2_25_320.onnx
    args.add_argument("--iou",type=float,
                      default=0.25,help="predict iou")
    args.add_argument("--conf",type=float,
                        default=0.32,help="predict conf")
    args.add_argument("--asconf",type=float,
                        default=0.92,help="predict assassin conf")
    args.add_argument("--msconf",type=float,
                        default=0.93,help="predict missile track conf")
    args.add_argument("--crop_size", type=float,
                      default=192, help="the portion to detect from the screen(=crop_window_height/screen_height)(It's always a rectangle)(from 0 to 1)")
    args.add_argument("--wait", type=float, default=0, help="wait time")
    args.add_argument("--target-fps", type=int, default=120, help="目标帧率限制")
    args.add_argument("--idle-sleep", type=float, default=0.006, help="空闲帧(无目标)额外休眠时间(秒)")
    args.add_argument("--verbos", type=bool, default=False, help="predict verbos")
    args.add_argument("--target_index", type=int,
                      default=0, help="target index")
    args.add_argument("--assassin_index", type=int,
                      default=80, help="背刺 index")
    args.add_argument("--missile_track_index", type=int,
                      default=81, help="导弹追踪图标 index")
    args.add_argument("--aim", type=bool, default=False, help="predict verbos")
    args.add_argument("--assassin", type=bool, default=False, help="predict verbos")
    args.add_argument("--half", type=bool, default=False,
                      help="use half to predict")

    args.add_argument('--show-window', type=bool, default=False,
                        help='是否显示实时检测窗口(若为True，若想关闭窗口请结束程序！)')
    args.add_argument('--top-most', type=bool, default=True, help='是否保持实时检测窗口置顶')
    args.add_argument('--resize-window', type=float, default=1 / 8, help='缩放实时检测窗口大小')
    args.add_argument('--thickness', type=int, default=3, help='画框粗细，必须大于1/resize-window')
    args.add_argument('--show-fps', type=bool, default=True, help='是否显示帧率')
    args.add_argument('--show-label', type=bool, default=True, help='是否显示标签')
    # args.add_argument("--mouse_speed", type=float,
    #                     default=5., help="mouse speed(mouse sensitivity in the game)")
    # args.add_argument("--smooth",type=int,
    #                   default=5,help="how smooth the mouse move(from 1. to 5.)")

    # 自监督训练数据保存
    args.add_argument('--imwrite', type=bool, default=False,
                      help='是否保存检测截图用于自监督训练')
    args.add_argument('--imwrite-path-aim', type=str, default='',
                      help='Aim模式截图保存路径 (320×320, 人物)')
    args.add_argument('--imwrite-path-assassin', type=str, default='',
                      help='Assassin模式截图保存路径 (160×160, 背刺图标)')
    args.add_argument('--imwrite-path-missile', type=str, default='',
                      help='Missile模式截图保存路径 (原始分辨率, 追踪标记)')

    # PID args
    args.add_argument("--pid", type=bool, default=True, help="use pid")
    args.add_argument("--Kp", type=float, default=4.6, help="Kp")
    args.add_argument("--Ki", type=float, default=0.35, help="Ki")
    args.add_argument("--Kd", type=float, default=0.01, help="Kd") # 0.24

    # Game settings
    args.add_argument("--sensitivity", type=int, default=12, help="mouse sensitivity")

    args = args.parse_args(args=[])
    return args
