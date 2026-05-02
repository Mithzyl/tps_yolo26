import sys
import threading

from PyQt5.QtCore import QSize, Qt
from PyQt5.QtWidgets import (
    QApplication, QWidget, QMainWindow, QPushButton, QVBoxLayout,
    QLabel, QHBoxLayout, QSlider, QFormLayout, QGroupBox,
    QDoubleSpinBox, QSpinBox, QScrollArea, QFrame, QSizePolicy,
    QLineEdit, QFileDialog
)

from args_ import ModelArgs
from ortmain import detect
from utils.PID import pid


# ── 暗色主题样式表 ──────────────────────────────────────────
STYLE_SHEET = """
QMainWindow {
    background-color: #1e1e2e;
}
QScrollArea {
    background-color: #1e1e2e;
    border: none;
}
QScrollArea QWidget {
    background-color: #1e1e2e;
}
QGroupBox {
    color: #cdd6f4;
    border: 1px solid #45475a;
    border-radius: 6px;
    margin-top: 14px;
    font-weight: bold;
    font-size: 12px;
    padding-top: 12px;
}
QGroupBox::title {
    subcontrol-origin: margin;
    left: 14px;
    padding: 0 6px;
    color: #cba6f7;
}
QLabel {
    color: #a6adc8;
    font-size: 12px;
}
QLabel#valueLabel {
    color: #cdd6f4;
    font-weight: bold;
    min-width: 36px;
}
QPushButton#detectBtn {
    background-color: #a6e3a1;
    color: #1e1e2e;
    border: none;
    border-radius: 6px;
    padding: 10px 24px;
    font-weight: bold;
    font-size: 14px;
}
QPushButton#detectBtn:checked {
    background-color: #f38ba8;
    color: #1e1e2e;
}
QPushButton#detectBtn:hover {
    background-color: #b4befe;
}
QPushButton#toggleBtn {
    background-color: #45475a;
    color: #cdd6f4;
    border: 1px solid #585b70;
    border-radius: 4px;
    padding: 5px 10px;
    font-size: 11px;
    font-weight: bold;
}
QPushButton#toggleBtn:checked {
    background-color: #a6e3a1;
    color: #1e1e2e;
    border-color: #a6e3a1;
}
QPushButton#toggleBtn:hover {
    background-color: #585b70;
}
QSlider::groove:horizontal {
    background: #45475a;
    height: 5px;
    border-radius: 2px;
}
QSlider::handle:horizontal {
    background: #cba6f7;
    width: 16px;
    height: 16px;
    margin: -6px 0;
    border-radius: 8px;
}
QSlider::handle:horizontal:hover {
    background: #b4befe;
}
QDoubleSpinBox, QSpinBox {
    background-color: #313244;
    color: #cdd6f4;
    border: 1px solid #45475a;
    border-radius: 4px;
    padding: 4px 8px;
    font-size: 12px;
    min-width: 72px;
}
QDoubleSpinBox:focus, QSpinBox:focus {
    border-color: #cba6f7;
}
QLineEdit {
    background-color: #313244;
    color: #cdd6f4;
    border: 1px solid #45475a;
    border-radius: 4px;
    padding: 4px 8px;
    font-size: 12px;
}
QLineEdit:focus {
    border-color: #cba6f7;
}
QDoubleSpinBox::up-button, QSpinBox::up-button {
    border: none;
    background: #45475a;
    width: 16px;
}
QDoubleSpinBox::down-button, QSpinBox::down-button {
    border: none;
    background: #45475a;
    width: 16px;
}
QFrame#separator {
    background-color: #45475a;
    max-height: 1px;
}
"""


def _make_double_spin(min_v, max_v, default, step, decimals=2):
    """快捷创建 QDoubleSpinBox"""
    sp = QDoubleSpinBox()
    sp.setMinimum(min_v)
    sp.setMaximum(max_v)
    sp.setValue(default)
    sp.setSingleStep(step)
    sp.setDecimals(decimals)
    sp.setAlignment(Qt.AlignRight)
    return sp


def _make_int_spin(min_v, max_v, default, step=1):
    """快捷创建 QSpinBox"""
    sp = QSpinBox()
    sp.setMinimum(min_v)
    sp.setMaximum(max_v)
    sp.setValue(default)
    sp.setSingleStep(step)
    sp.setAlignment(Qt.AlignRight)
    return sp


def _add_row(form: QFormLayout, label: str, widget):
    """给 QFormLayout 添加一行, label 右对齐"""
    lbl = QLabel(label)
    lbl.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
    form.addRow(lbl, widget)


class Window(QMainWindow):
    def __init__(self):
        super().__init__()
        self.signal = False

        # 共享状态对象，GUI 修改→检测线程实时可见
        self.args = ModelArgs()
        self.pid = pid(self.args.mouse_sens, self.args.Kp, self.args.Ki, self.args.Kd)

        self.setWindowTitle("TPS 控制台")
        self.setFixedSize(QSize(340, 920))
        self.setStyleSheet(STYLE_SHEET)

        self._init_ui()

    # ── UI 构建 ──────────────────────────────────────────────
    def _init_ui(self):
        # 外层容器 (ScrollArea 包裹, 以备未来更多控件)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)

        container = QWidget()
        main_layout = QVBoxLayout(container)
        main_layout.setContentsMargins(12, 10, 12, 12)
        main_layout.setSpacing(8)

        # ── 1. 检测开关 + 预览窗口 ──
        btn_row = QHBoxLayout()
        btn_row.setSpacing(8)

        self.detect_button = QPushButton("  开始检测")
        self.detect_button.setObjectName("detectBtn")
        self.detect_button.setCheckable(True)
        self.detect_button.setCursor(Qt.PointingHandCursor)
        self.detect_button.clicked.connect(self._on_start_stop)
        self.detect_button.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        btn_row.addWidget(self.detect_button)

        self.preview_button = QPushButton("预览: 关")
        self.preview_button.setObjectName("toggleBtn")
        self.preview_button.setCheckable(True)
        self.preview_button.setChecked(False)
        self.preview_button.setCursor(Qt.PointingHandCursor)
        self.preview_button.setFixedWidth(76)
        self.preview_button.clicked.connect(self._on_toggle_preview)
        btn_row.addWidget(self.preview_button)

        main_layout.addLayout(btn_row)

        # ── 热键提示 ──
        hotkey_tip = QLabel("F1:瞄准  |  F2:背刺  |  F3:导弹  |  Home:退出")
        hotkey_tip.setStyleSheet("color: #6c7086; font-size: 11px;")
        hotkey_tip.setAlignment(Qt.AlignCenter)
        hotkey_tip.setWordWrap(True)
        main_layout.addWidget(hotkey_tip)

        main_layout.addWidget(self._sep())

        # ── 2. 瞄准参数 ──
        main_layout.addWidget(self._build_aim_group())

        # ── 3. 推理参数 (实时生效) ──
        main_layout.addWidget(self._build_infer_group())

        # ── 4. 导弹设置 ──
        main_layout.addWidget(self._build_missile_group())

        # ── 5. 自监督训练数据保存 ──
        main_layout.addWidget(self._build_imwrite_group())

        main_layout.addStretch()
        scroll.setWidget(container)
        self.setCentralWidget(scroll)

    # ── 瞄准参数区 ──
    def _build_aim_group(self):
        grp = QGroupBox("瞄准参数")

        # 灵敏度滑条
        sens_layout = QHBoxLayout()
        sens_label = QLabel("灵敏度")
        sens_label.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        sens_label.setMinimumWidth(70)

        self.sens_slider = QSlider(Qt.Horizontal)
        self.sens_slider.setMinimum(1)
        self.sens_slider.setMaximum(100)
        self.sens_slider.setSingleStep(1)
        self.sens_slider.setValue(self.args.mouse_sens)
        self.sens_slider.valueChanged.connect(self._on_sensitivity)

        self.sens_text = QLabel(str(self.args.mouse_sens))
        self.sens_text.setObjectName("valueLabel")
        self.sens_text.setAlignment(Qt.AlignCenter)

        sens_layout.addWidget(sens_label)
        sens_layout.addWidget(self.sens_slider, 1)
        sens_layout.addWidget(self.sens_text)

        # PID 输入
        pid_form = QFormLayout()
        pid_form.setSpacing(4)

        self.kp_spin = _make_double_spin(0.1, 50.0, self.args.Kp, 0.1)
        self.kp_spin.valueChanged.connect(self._on_kp)
        _add_row(pid_form, "Kp", self.kp_spin)

        self.ki_spin = _make_double_spin(0.0, 10.0, self.args.Ki, 0.01)
        self.ki_spin.valueChanged.connect(self._on_ki)
        _add_row(pid_form, "Ki", self.ki_spin)

        self.kd_spin = _make_double_spin(0.0, 10.0, self.args.Kd, 0.01)
        self.kd_spin.valueChanged.connect(self._on_kd)
        _add_row(pid_form, "Kd", self.kd_spin)

        layout = QVBoxLayout(grp)
        layout.addLayout(sens_layout)
        layout.addLayout(pid_form)
        return grp

    # ── 推理参数区 (实时生效) ──
    def _build_infer_group(self):
        grp = QGroupBox("推理参数 (实时生效)")

        form = QFormLayout()
        form.setSpacing(4)

        # Aim 置信度
        self.conf_spin = _make_double_spin(0.05, 0.99, self.args.conf, 0.01)
        self.conf_spin.valueChanged.connect(self._on_conf)
        _add_row(form, "Aim 置信度", self.conf_spin)

        # Assassin 置信度
        self.asconf_spin = _make_double_spin(0.05, 0.99, self.args.asconf, 0.01)
        self.asconf_spin.valueChanged.connect(self._on_asconf)
        _add_row(form, "背刺 置信度", self.asconf_spin)

        # Missile 置信度
        self.msconf_spin = _make_double_spin(0.05, 0.99, self.args.msconf, 0.01)
        self.msconf_spin.valueChanged.connect(self._on_msconf)
        _add_row(form, "导弹 置信度", self.msconf_spin)

        # 目标帧率
        self.fps_spin = _make_int_spin(10, 300, self.args.target_fps, 10)
        self.fps_spin.valueChanged.connect(self._on_target_fps)
        _add_row(form, "目标帧率", self.fps_spin)

        # 帧间等待
        self.wait_spin = _make_double_spin(0.0, 0.1, self.args.wait, 0.001, 3)
        self.wait_spin.valueChanged.connect(self._on_wait)
        _add_row(form, "帧间等待(s)", self.wait_spin)

        # 调试输出 (verbose)
        verbose_row = QHBoxLayout()
        verbose_label = QLabel("调试输出")
        verbose_label.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        verbose_label.setMinimumWidth(0)

        self.verbose_btn = QPushButton("关")
        self.verbose_btn.setObjectName("toggleBtn")
        self.verbose_btn.setCheckable(True)
        self.verbose_btn.setChecked(self.args.verbose)
        self.verbose_btn.setCursor(Qt.PointingHandCursor)
        self.verbose_btn.clicked.connect(self._on_toggle_verbose)
        self.verbose_btn.setFixedWidth(74)
        verbose_row.addWidget(verbose_label)
        verbose_row.addWidget(self.verbose_btn)
        verbose_row.addStretch()
        form.addRow(verbose_row)

        layout = QVBoxLayout(grp)
        layout.addLayout(form)
        return grp

    # ── 导弹设置区 ──
    def _build_missile_group(self):
        grp = QGroupBox("导弹设置")

        form = QFormLayout()
        form.setSpacing(4)

        self.steps_spin = _make_int_spin(1, 30, self.args.move_steps, 1)
        self.steps_spin.valueChanged.connect(self._on_move_steps)
        _add_row(form, "移动次数", self.steps_spin)

        self.ratio_spin = _make_double_spin(0.01, 2.0, self.args.first_move_ratio, 0.01)
        self.ratio_spin.valueChanged.connect(self._on_first_move_ratio)
        _add_row(form, "首移比例", self.ratio_spin)

        layout = QVBoxLayout(grp)
        layout.addLayout(form)
        return grp

    # ── 自监督训练数据保存区 ──
    def _build_imwrite_group(self):
        grp = QGroupBox("自监督训练数据")

        # 开关行
        toggle_row = QHBoxLayout()
        toggle_row.setSpacing(8)

        toggle_label = QLabel("保存截图")
        toggle_label.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        toggle_label.setMinimumWidth(64)

        self.imwrite_btn = QPushButton("关")
        self.imwrite_btn.setObjectName("toggleBtn")
        self.imwrite_btn.setCheckable(True)
        self.imwrite_btn.setChecked(self.args.imwrite_enable)
        self.imwrite_btn.setCursor(Qt.PointingHandCursor)
        self.imwrite_btn.clicked.connect(self._on_toggle_imwrite)
        self.imwrite_btn.setFixedWidth(74)
        toggle_row.addWidget(toggle_label)
        toggle_row.addWidget(self.imwrite_btn)
        toggle_row.addStretch()

        layout = QVBoxLayout(grp)
        layout.setSpacing(4)
        layout.addLayout(toggle_row)

        # ── 辅助: 创建一行路径控件 ──
        def _make_path_row(label_text, edit_attr, path_attr, browse_handler):
            row = QHBoxLayout()
            row.setSpacing(2)
            lbl = QLabel(label_text)
            lbl.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
            lbl.setMinimumWidth(64)
            edit = QLineEdit()
            edit.setPlaceholderText("路径...")
            edit.setText(getattr(self.args, path_attr))
            edit.textChanged.connect(
                lambda text, pa=path_attr: self._on_imwrite_path_change(text, pa))
            edit.setMinimumWidth(110)
            setattr(self, edit_attr, edit)
            btn = QPushButton("...")
            btn.setObjectName("toggleBtn")
            btn.setFixedWidth(28)
            btn.setCursor(Qt.PointingHandCursor)
            btn.clicked.connect(browse_handler)
            row.addWidget(lbl)
            row.addWidget(edit, 1)
            row.addWidget(btn)
            return row

        # Aim (320×320)
        layout.addLayout(_make_path_row(
            "Aim", "imwrite_path_aim_edit", "imwrite_path_aim",
            self._on_browse_imwrite_aim))
        # Assassin (160×160)
        layout.addLayout(_make_path_row(
            "背刺", "imwrite_path_assassin_edit", "imwrite_path_assassin",
            self._on_browse_imwrite_assassin))
        # Missile (原始分辨率)
        layout.addLayout(_make_path_row(
            "导弹", "imwrite_path_missile_edit", "imwrite_path_missile",
            self._on_browse_imwrite_missile))

        return grp

    @staticmethod
    def _sep():
        f = QFrame()
        f.setObjectName("separator")
        f.setFrameShape(QFrame.HLine)
        return f

    # ── 信号处理 ─────────────────────────────────────────────
    def _on_start_stop(self, checked):
        if checked:
            self.args.update(True)
            t1 = threading.Thread(target=detect, args=(self.args, self.pid), daemon=True)
            t1.start()
            self.detect_button.setText("  停止检测")
        else:
            self.args.update(False)
            self.detect_button.setText("  开始检测")

    def _on_toggle_preview(self, checked):
        self.args.show_window = checked
        self.preview_button.setText("预览: 开" if checked else "预览: 关")

    # ── 瞄准参数 ──
    def _on_sensitivity(self, val):
        self.sens_text.setText(str(val))
        self.args.mouse_sens = val
        self.pid.update(val, self.args.Kp, self.args.Ki, self.args.Kd)

    def _on_kp(self, val):
        self.args.Kp = val
        self.pid.set_p(val)

    def _on_ki(self, val):
        self.args.Ki = val
        self.pid.set_i(val)

    def _on_kd(self, val):
        self.args.Kd = val
        self.pid.set_d(val)

    # ── 推理参数 (直接写入 model_args → 检测线程下帧生效) ──
    def _on_conf(self, val):
        self.args.conf = val
        self.args._mark_changed()

    def _on_asconf(self, val):
        self.args.asconf = val
        self.args._mark_changed()

    def _on_msconf(self, val):
        self.args.msconf = val
        self.args._mark_changed()

    def _on_target_fps(self, val):
        self.args.target_fps = val
        self.args._mark_changed()

    def _on_wait(self, val):
        self.args.wait = val
        self.args._mark_changed()

    # ── 导弹参数 ──
    def _on_move_steps(self, val):
        self.args.set_move_steps(val)

    def _on_first_move_ratio(self, val):
        self.args.set_first_move_ratio(val)

    # ── 自监督训练 ──
    def _on_toggle_imwrite(self, checked):
        self.args.imwrite_enable = checked
        self.args._mark_changed()
        self.imwrite_btn.setText("开" if checked else "关")

    def _on_imwrite_path_change(self, text, path_attr):
        setattr(self.args, path_attr, text)
        self.args._mark_changed()

    def _on_browse_imwrite_aim(self):
        d = QFileDialog.getExistingDirectory(
            self, "Aim(320×320 人物) 保存目录", self.args.imwrite_path_aim or ".")
        if d: self.imwrite_path_aim_edit.setText(d)

    def _on_browse_imwrite_assassin(self):
        d = QFileDialog.getExistingDirectory(
            self, "背刺(160×160 图标) 保存目录", self.args.imwrite_path_assassin or ".")
        if d: self.imwrite_path_assassin_edit.setText(d)

    def _on_browse_imwrite_missile(self):
        d = QFileDialog.getExistingDirectory(
            self, "导弹(原始分辨率 追踪标记) 保存目录", self.args.imwrite_path_missile or ".")
        if d: self.imwrite_path_missile_edit.setText(d)

    def _on_toggle_verbose(self, checked):
        self.args.verbose = checked
        self.verbose_btn.setText("开" if checked else "关")


def run_app():
    app = QApplication(sys.argv)
    window = Window()
    window.show()
    sys.exit(app.exec())


if __name__ == '__main__':
    run_app()
