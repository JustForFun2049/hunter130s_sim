"""Hunter130S desktop presentation and operator controls."""

from math import hypot
from time import perf_counter

import numpy as np
from PySide6.QtCore import QEvent, QSize, Qt, QTimer
from PySide6.QtWidgets import (
    QApplication,
    QButtonGroup,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QSlider,
    QVBoxLayout,
    QWidget,
)

from .policies import POLICY_DT
from .simulation import Simulation
from .theme import icon
from .viewport import Viewport

Key = Qt.Key
DIRECTIONS = (
    (Key.Key_Q, "Q", "左转"),
    (Key.Key_W, "W", "前进"),
    (Key.Key_E, "E", "右转"),
    (Key.Key_A, "A", "左移"),
    (Key.Key_S, "S", "后退"),
    (Key.Key_D, "D", "右移"),
)
ARROW_KEYS = {
    Key.Key_Up: Key.Key_W,
    Key.Key_Down: Key.Key_S,
    Key.Key_Left: Key.Key_A,
    Key.Key_Right: Key.Key_D,
}
MOVEMENT_KEYS = {direction for direction, _, _ in DIRECTIONS} | ARROW_KEYS.keys()


def label(text: str, role: str = "") -> QLabel:
    widget = QLabel(text)
    widget.setProperty("role", role)
    return widget


def separator() -> QFrame:
    line = QFrame()
    line.setObjectName("line")
    line.setFixedHeight(1)
    return line


def format_time(seconds: float) -> str:
    minutes, seconds = divmod(int(seconds + 1e-6), 60)
    return f"{minutes:02d}:{seconds:02d}"


class MainWindow(QMainWindow):
    def __init__(self, simulation: Simulation):
        super().__init__()
        self.sim = simulation
        self.setWindowTitle("Hunter130S · 机器人仿真展示")
        self.setWindowIcon(icon("hunter", "#ffae80", size=24))
        self.resize(1360, 820)
        self.setMinimumSize(920, 600)
        self.paused = False
        self.pressed_keys = set()
        self.pressed_buttons = set()
        self.keycaps = {}
        self.selected_dance = 0
        self.last_recovery = self.sim.recoveries
        self.recovered_until = 0.0
        self.render_error = False

        self.viewport = Viewport(simulation)
        self.viewport.follow_changed.connect(self.follow_changed)
        self.viewport.renderer_failed.connect(
            self.show_render_error, Qt.ConnectionType.QueuedConnection
        )

        root = QWidget(objectName="root")
        layout = QVBoxLayout(root)
        layout.setContentsMargins(22, 16, 22, 14)
        layout.setSpacing(15)
        layout.addLayout(self.build_header())
        workspace = QHBoxLayout()
        workspace.setSpacing(14)
        workspace.addWidget(self.build_stage(), 1)
        workspace.addWidget(self.build_sidebar())
        layout.addLayout(workspace, 1)
        layout.addLayout(self.build_footer())
        self.setCentralWidget(root)

        app = QApplication.instance()
        app.installEventFilter(self)
        self.accumulated = 0.0
        self.last_tick = perf_counter()
        self.timer = QTimer(self, timerType=Qt.TimerType.PreciseTimer)
        self.timer.timeout.connect(self.tick)
        self.timer.start(16)
        QTimer.singleShot(1000, self.check_renderer)
        self.viewport.setFocus()
        self.update_status()

    def build_header(self) -> QHBoxLayout:
        header = QHBoxLayout()
        header.setSpacing(9)
        mark = QFrame(objectName="brandMark")
        mark.setFixedSize(45, 45)
        mark_layout = QHBoxLayout(mark)
        mark_layout.setContentsMargins(0, 0, 0, 0)
        glyph = QLabel(alignment=Qt.AlignmentFlag.AlignCenter)
        glyph.setPixmap(icon("hunter", "#ffae80", size=28).pixmap(QSize(28, 28), 2))
        mark_layout.addWidget(glyph)
        header.addWidget(mark)

        names = QVBoxLayout()
        names.setSpacing(0)
        names.setContentsMargins(4, 0, 0, 0)
        title = QLabel("Hunter130S", objectName="appTitle")
        names.addWidget(title)
        names.addWidget(label("机器人仿真展示", "small"))
        header.addLayout(names)
        header.addStretch()

        self.live_status = QLabel("●  实时运行", objectName="liveStatus")
        self.live_status.setFixedHeight(36)
        header.addWidget(self.live_status)
        header.addSpacing(4)
        self.pause_icon = icon("pause")
        self.resume_icon = icon("play")
        self.pause_button = QPushButton(
            self.pause_icon, "暂停", clicked=self.toggle_pause
        )
        self.pause_button.setToolTip("空格键 · 暂停或继续仿真")
        header.addWidget(self.pause_button)
        reset = QPushButton(icon("reset"), "重置", clicked=self.reset_scene)
        reset.setToolTip("R · 恢复起点、站姿与相机")
        header.addWidget(reset)
        self.fullscreen_button = QPushButton(
            icon("fullscreen"), "全屏", clicked=self.toggle_fullscreen
        )
        self.fullscreen_button.setToolTip("F11 · 切换全屏")
        header.addWidget(self.fullscreen_button)
        return header

    def build_stage(self) -> QFrame:
        card = QFrame()
        card.setProperty("role", "card")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(1, 1, 1, 1)
        layout.setSpacing(0)

        header = QHBoxLayout()
        header.setContentsMargins(15, 10, 11, 10)
        header.setSpacing(12)
        header.addWidget(label("仿真视窗", "section"))
        self.scene_mode = QLabel(objectName="sceneMode")
        header.addWidget(self.scene_mode)
        header.addStretch()
        self.follow_button = QPushButton(
            icon("follow"), "跟随相机", objectName="follow", checkable=True
        )
        self.follow_button.setChecked(True)
        self.follow_button.toggled.connect(self.viewport.set_following)
        self.follow_button.setToolTip("跟随机器人在场地移动")
        header.addWidget(self.follow_button)
        view_reset = QPushButton(
            icon("target"), "复位视角", clicked=self.viewport.reset_camera
        )
        header.addWidget(view_reset)
        layout.addLayout(header)
        layout.addWidget(self.viewport, 1)

        hints = QHBoxLayout()
        hints.setSpacing(14)
        hints.setContentsMargins(15, 9, 15, 10)
        for mouse, action in (
            ("左键", "旋转视角"),
            ("中键", "平移视角"),
            ("右键", "拖拽施力"),
            ("滚轮", "缩放"),
        ):
            hints.addWidget(
                label(
                    f"<span style='color:#dce6f2'>{mouse}</span>&nbsp; {action}",
                    "small",
                )
            )
        hints.addStretch()
        layout.addLayout(hints)
        return card

    def build_sidebar(self) -> QScrollArea:
        sidebar = QWidget(objectName="sidebar")
        layout = QVBoxLayout(sidebar)
        layout.setContentsMargins(0, 0, 1, 0)
        layout.setSpacing(14)
        layout.addWidget(self.build_movement())
        layout.addWidget(self.build_dances())
        layout.addStretch()

        scroll = QScrollArea(widgetResizable=True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setFixedWidth(318)
        scroll.setWidget(sidebar)
        return scroll

    def section(self, title: str, glyph: str) -> tuple[QFrame, QVBoxLayout]:
        card = QFrame()
        card.setProperty("role", "card")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(16, 14, 16, 15)
        layout.setSpacing(10)
        heading = QHBoxLayout()
        heading.setSpacing(8)
        section_icon = QLabel()
        section_icon.setPixmap(icon(glyph, "#ffb58b").pixmap(QSize(18, 18), 2))
        heading.addWidget(section_icon)
        heading.addWidget(label(title, "section"))
        heading.addStretch()
        layout.addLayout(heading)
        return card, layout

    def build_movement(self) -> QFrame:
        card, layout = self.section("移动控制", "keyboard")
        keys = QGridLayout()
        keys.setSpacing(6)
        for index, (key, shortcut, name) in enumerate(DIRECTIONS):
            button = QPushButton(f"{shortcut}  {name}", objectName="keycap")
            button.setFixedHeight(38)
            button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            button.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
            button.pressed.connect(
                lambda direction=key: self.set_button(direction, True)
            )
            button.released.connect(
                lambda direction=key: self.set_button(direction, False)
            )
            self.keycaps[key] = button
            keys.addWidget(button, index // 3, index % 3)
        layout.addLayout(keys)
        layout.addWidget(label("方向键也可控制前后左右移动", "small"))
        layout.addWidget(separator())

        speed_line = QHBoxLayout()
        speed_line.addWidget(label("前进速度"))
        speed_line.addStretch()
        self.speed_text = label("", "mono")
        speed_line.addWidget(self.speed_text)
        layout.addLayout(speed_line)
        self.speed = QSlider(Qt.Orientation.Horizontal)
        self.speed.setRange(40, 100)
        self.speed.setValue(80)
        self.speed.setFixedHeight(18)
        self.speed.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        self.speed.setAccessibleName("前进速度")
        self.speed.valueChanged.connect(self.speed_changed)
        self.speed_changed(self.speed.value())
        layout.addWidget(self.speed)
        return card

    def build_dances(self) -> QFrame:
        clips = self.sim.mimic.clips
        card, layout = self.section(f"舞蹈表演 · {len(clips)} 段", "music")
        items = QWidget()
        choices = QVBoxLayout(items)
        choices.setContentsMargins(0, 0, 4, 0)
        row_height, gap = 39, 6
        choices.setSpacing(gap)
        self.dance_choices = QButtonGroup(self)
        for index, clip in enumerate(clips):
            row = QPushButton(objectName="danceOption", checkable=True)
            row.setFixedHeight(row_height)
            row.setAccessibleName(f"{clip.title}，{int(clip.seconds)} 秒")
            content = QHBoxLayout(row)
            content.setContentsMargins(11, 0, 10, 0)
            title, duration = (
                label(clip.title),
                label(format_time(clip.seconds), "mono"),
            )
            title.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
            duration.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
            content.addWidget(title)
            content.addStretch()
            content.addWidget(duration)
            self.dance_choices.addButton(row, index)
            choices.addWidget(row)
        self.dance_choices.button(0).setChecked(True)
        self.dance_choices.idClicked.connect(self.select_dance)

        dance_list = QScrollArea(widgetResizable=True)
        dance_list.setFrameShape(QFrame.Shape.NoFrame)
        dance_list.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        dance_list.setAccessibleName("舞蹈动作列表")
        shown_rows = min(5, len(clips))
        dance_list.setFixedHeight(shown_rows * (row_height + gap) - gap)
        dance_list.setWidget(items)
        layout.addWidget(dance_list)

        self.dance_progress = QProgressBar(textVisible=False)
        self.dance_progress.setAccessibleName("舞蹈进度")
        self.dance_progress.setFixedHeight(4)
        layout.addWidget(self.dance_progress)
        self.dance_time = label("", "mono")
        layout.addWidget(self.dance_time)

        self.play_icon = icon("play", "#281b17")
        self.stop_icon = icon("stop", "#281b17")
        self.dance_button = QPushButton(
            self.play_icon,
            "播放舞蹈",
            objectName="playDance",
            clicked=self.toggle_dance,
        )
        self.dance_button.setFixedHeight(41)
        layout.addWidget(self.dance_button)
        return card

    def build_footer(self) -> QHBoxLayout:
        footer = QHBoxLayout()
        footer.setContentsMargins(2, 0, 2, 0)
        footer.addWidget(label("MuJoCo   /   29 个关节   /   50 Hz 策略", "small"))
        footer.addStretch()
        self.force_text = label("", "mono")
        self.force_text.setObjectName("forceValue")
        footer.addWidget(self.force_text)
        footer.addSpacing(16)
        self.position_text = label("", "mono")
        footer.addWidget(self.position_text)
        return footer

    def speed_changed(self, value: int) -> None:
        self.speed_text.setText(f"{value / 100:.2f} m/s")

    def select_dance(self, index: int) -> None:
        self.selected_dance = index
        self.update_status()

    def toggle_dance(self) -> None:
        if self.sim.dance is None:
            self.clear_input()
            self.sim.play_dance(self.selected_dance)
            self.set_paused(False)
        else:
            self.sim.stop_dance()
        self.update_status()

    def toggle_pause(self) -> None:
        self.set_paused(not self.paused)

    def set_paused(self, paused: bool) -> None:
        self.paused = paused
        self.accumulated = 0.0
        self.clear_input()
        self.viewport.pull_enabled = not paused
        if paused:
            self.viewport.cancel_drag()
        self.pause_button.setText("继续" if paused else "暂停")
        self.pause_button.setIcon(self.resume_icon if paused else self.pause_icon)
        self.live_status.setText("●  已暂停" if paused else "●  实时运行")
        self.set_style_property(self.live_status, "paused", paused)
        self.update_status()

    def reset_scene(self) -> None:
        self.viewport.cancel_drag()
        self.sim.reset()
        self.recovered_until = 0.0
        self.set_paused(False)
        self.viewport.set_following(True)
        self.viewport.reset_camera()

    def toggle_fullscreen(self) -> None:
        if self.isFullScreen():
            self.showNormal()
        else:
            self.showFullScreen()

    def follow_changed(self, following: bool) -> None:
        self.follow_button.setChecked(following)

    def set_button(self, key: Key, pressed: bool) -> None:
        if pressed:
            self.pressed_buttons.add(key)
        else:
            self.pressed_buttons.discard(key)
        self.highlight_keys()

    def clear_input(self) -> None:
        self.pressed_keys.clear()
        self.pressed_buttons.clear()
        for button in self.keycaps.values():
            button.setDown(False)
        self.highlight_keys()

    @staticmethod
    def set_style_property(widget: QWidget, name: str, value: bool) -> None:
        if widget.property(name) != value:
            widget.setProperty(name, value)
            widget.style().unpolish(widget)
            widget.style().polish(widget)
            widget.update()

    def active_keys(self) -> set:
        return {
            ARROW_KEYS.get(key, key) for key in self.pressed_keys
        } | self.pressed_buttons

    def highlight_keys(self) -> None:
        active = self.active_keys()
        for direction, button in self.keycaps.items():
            self.set_style_property(button, "active", direction in active)

    def requested_velocity(self) -> np.ndarray:
        keys = self.active_keys()
        x = int(Key.Key_W in keys) - int(Key.Key_S in keys)
        y = int(Key.Key_A in keys) - int(Key.Key_D in keys)
        yaw = int(Key.Key_Q in keys) - int(Key.Key_E in keys)
        diagonal = max(1, hypot(x, y))
        speed = self.speed.value() / 100
        forward = speed if x >= 0 else min(0.55, speed)
        # The deployed gait takes a step reliably above its low-speed dead zone.
        turn_step = 0.43 if yaw and not (x or y) else 0.0
        side = 1.0 + 0.22 * speed
        return np.array(
            (x * forward / diagonal + turn_step, y * side / diagonal, 0.95 * yaw)
        )

    def eventFilter(self, watched, event) -> bool:
        event_type = event.type()
        if event_type not in (QEvent.Type.KeyPress, QEvent.Type.KeyRelease):
            return super().eventFilter(watched, event)
        if not isinstance(watched, QWidget) or watched.window() is not self:
            return False
        key, down = event.key(), event_type == QEvent.Type.KeyPress
        if event.modifiers() & (
            Qt.KeyboardModifier.ControlModifier
            | Qt.KeyboardModifier.AltModifier
            | Qt.KeyboardModifier.MetaModifier
        ):
            if not down and key in self.pressed_keys:
                self.pressed_keys.discard(key)
                self.highlight_keys()
            return False
        if key in MOVEMENT_KEYS and not (key in ARROW_KEYS and watched is self.speed):
            if not event.isAutoRepeat():
                if down and not (self.paused or self.sim.dance):
                    self.pressed_keys.add(key)
                elif not down:
                    self.pressed_keys.discard(key)
                self.highlight_keys()
            return True
        shortcuts = {
            Key.Key_R: self.reset_scene,
            Key.Key_F11: self.toggle_fullscreen,
            Key.Key_Escape: self.escape,
            Key.Key_Space: self.toggle_pause,
        }
        if isinstance(watched, QPushButton):
            shortcuts[Key.Key_Return] = shortcuts[Key.Key_Enter] = watched.click
        if key in shortcuts:
            if down and not event.isAutoRepeat():
                shortcuts[key]()
            return True
        return False

    def escape(self) -> None:
        if self.viewport.dragging_robot:
            self.viewport.cancel_drag()
        elif self.sim.dance is not None:
            self.sim.stop_dance()
        elif self.isFullScreen():
            self.toggle_fullscreen()

    def changeEvent(self, event) -> None:
        if event.type() == QEvent.Type.ActivationChange and not self.isActiveWindow():
            self.clear_input()
            self.viewport.cancel_drag()
        if event.type() == QEvent.Type.WindowStateChange:
            self.fullscreen_button.setText(
                "退出全屏" if self.isFullScreen() else "全屏"
            )
        super().changeEvent(event)

    def tick(self) -> None:
        now = perf_counter()
        elapsed = min(now - self.last_tick, 0.10)
        self.last_tick = now
        if not self.paused:
            self.accumulated += elapsed
            command = self.requested_velocity()
            while self.accumulated >= POLICY_DT:
                self.sim.step(command)
                self.accumulated -= POLICY_DT
            if self.sim.recoveries != self.last_recovery:
                self.last_recovery = self.sim.recoveries
                self.recovered_until = now + 2.5
                self.viewport.cancel_drag()
                self.clear_input()
        self.viewport.follow_robot(elapsed)
        self.viewport.update()
        self.update_status()

    def update_status(self) -> None:
        dance = self.sim.dance
        dragging = self.viewport.dragging_robot
        phase = dance.phase if dance else "idle"
        if dragging:
            state = "受力中" if self.sim.pull_strength >= 1.0 else "已选中施力点"
        elif self.paused:
            state = "仿真已暂停"
        elif perf_counter() < self.recovered_until:
            state = "失稳后已复位"
        elif dance:
            state = {
                "preparing": "准备舞蹈",
                "playing": "正在跳舞",
                "returning": "返回站姿",
            }[phase]
        else:
            state = "AMP 行走" if self.active_keys() else "站立待命"
        self.scene_mode.setText(f"·  {state}")
        self.set_style_property(
            self.scene_mode, "active", bool(dance or dragging or self.active_keys())
        )

        for button in self.keycaps.values():
            button.setEnabled(not (self.paused or dance))
        for button in self.dance_choices.buttons():
            button.setEnabled(dance is None)
        dancing = dance is not None
        self.dance_button.setEnabled(phase != "returning")
        if self.dance_button.property("dancing") != dancing:
            self.dance_button.setProperty("dancing", dancing)
            self.dance_button.setText("结束舞蹈" if dancing else "播放舞蹈")
            self.dance_button.setIcon(self.stop_icon if dancing else self.play_icon)
        clip = self.sim.mimic.clips[self.selected_dance]
        duration = clip.seconds
        progress = dance.progress if dance else 0.0
        self.dance_progress.setRange(0, round(duration * 1000))
        self.dance_progress.setValue(round(progress * 1000))
        self.dance_time.setText(
            f"{clip.title}   {format_time(progress)} / {format_time(duration)}"
        )
        self.force_text.setText(
            f"外力 {self.sim.pull_strength:3.0f} N    峰值 {self.sim.peak_pull_strength:3.0f} N"
        )
        self.set_style_property(
            self.force_text, "active", self.sim.pull_strength >= 1.0
        )
        self.position_text.setText(
            f"X {self.sim.root[0]:+6.2f} m    Y {self.sim.root[1]:+6.2f} m"
        )

    def check_renderer(self) -> None:
        if self.isVisible() and not self.viewport.isValid():
            self.show_render_error("无法创建 OpenGL 上下文。请检查桌面会话和显卡驱动。")

    def show_render_error(self, detail: str) -> None:
        if not self.render_error:
            self.render_error = True
            self.timer.stop()
            QMessageBox.critical(self, "无法显示 MuJoCo 场景", detail)
            self.close()

    def closeEvent(self, event) -> None:
        self.timer.stop()
        QApplication.instance().removeEventFilter(self)
        self.viewport.release_gl()
        super().closeEvent(event)
