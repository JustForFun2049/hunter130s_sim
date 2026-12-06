"""Colors, typography and small line icons for the desktop controls."""

from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPen, QPixmap, QPolygonF

ICONS = {
    "hunter": (
        ((5, 4), (5, 16), (8, 13), (12, 13), (15, 16), (15, 4)),
        ((8, 8), (12, 8)),
    ),
    "pause": (((7, 4), (7, 16)), ((13, 4), (13, 16))),
    "play": (((7, 4), (16, 10), (7, 16), (7, 4)),),
    "stop": (((5, 5), (15, 5), (15, 15), (5, 15), (5, 5)),),
    "reset": (
        ((4, 8), (4, 3)),
        ((4, 8), (9, 8)),
        ((4, 8), (7, 5), (11, 4), (15, 6), (17, 10), (15, 14), (11, 16), (7, 15)),
    ),
    "fullscreen": (
        ((3, 7), (3, 3), (7, 3)),
        ((13, 3), (17, 3), (17, 7)),
        ((17, 13), (17, 17), (13, 17)),
        ((7, 17), (3, 17), (3, 13)),
    ),
    "follow": (
        (
            (2, 10),
            (6, 6),
            (10, 5),
            (14, 6),
            (18, 10),
            (14, 14),
            (10, 15),
            (6, 14),
            (2, 10),
        ),
        ((10, 8), (12, 10), (10, 12), (8, 10), (10, 8)),
    ),
    "target": (
        ((3, 7), (3, 3), (7, 3)),
        ((13, 3), (17, 3), (17, 7)),
        ((17, 13), (17, 17), (13, 17)),
        ((7, 17), (3, 17), (3, 13)),
        ((7, 10), (13, 10)),
        ((10, 7), (10, 13)),
    ),
    "music": (
        ((7, 14), (7, 5), (15, 3), (15, 12)),
        ((7, 9), (15, 7)),
        ((7, 14), (6, 16), (3, 16), (3, 14), (5, 13), (7, 14)),
        ((15, 12), (14, 14), (11, 14), (11, 12), (13, 11), (15, 12)),
    ),
    "keyboard": (
        ((2, 5), (18, 5), (18, 15), (2, 15), (2, 5)),
        ((5, 8), (6, 8)),
        ((9, 8), (10, 8)),
        ((13, 8), (14, 8)),
        ((6, 12), (14, 12)),
    ),
}


def icon(name: str, color: str = "#c3cfde", *, size: int = 18) -> QIcon:
    pixels = QPixmap(size * 2, size * 2)
    pixels.setDevicePixelRatio(2)
    pixels.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixels)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.scale(size / 20, size / 20)
    painter.setPen(
        QPen(
            QColor(color),
            1.55,
            Qt.PenStyle.SolidLine,
            Qt.PenCapStyle.RoundCap,
            Qt.PenJoinStyle.RoundJoin,
        )
    )
    for stroke in ICONS[name]:
        painter.drawPolyline(QPolygonF([QPointF(x, y) for x, y in stroke]))
    painter.end()
    return QIcon(pixels)


STYLESHEET = """
QWidget { color: #e8eef6; font-size: 13px; }
QWidget#root { background: #10151e; }
QScrollArea, QWidget#sidebar { background: transparent; border: none; }
QFrame[role="card"] { background: #18212d; border: 1px solid #2b384a; border-radius: 15px; }
QFrame#brandMark { background: #3b2924; border: 1px solid #644335; border-radius: 13px; }
QLabel#appTitle { font-size: 26px; font-weight: 700; color: #f5f7fa; }
QLabel#subtitle, QLabel[role="muted"] { color: #9faec1; }
QLabel[role="section"] { color: #f0f4fa; font-size: 16px; font-weight: 700; }
QLabel[role="accent"] { color: #ffb58b; }
QLabel[role="small"] { color: #9faec1; font-size: 12px; }
QLabel[role="mono"] { color: #bdccdd; font-family: "DejaVu Sans Mono", monospace; font-size: 12px; }
QLabel#sceneMode { color: #bdcada; font-size: 12px; }
QLabel#sceneMode[active="true"] { color: #ffbd99; }
QLabel#forceValue[active="true"] { color: #ffbd99; }
QFrame#line { background-color: #2b384a; border: none; }
QLabel#liveStatus { background: #172d2b; color: #9be4cd; border: 1px solid #2a4e48;
                    border-radius: 10px; padding: 7px 11px; font-weight: 600; }
QLabel#liveStatus[paused="true"] { background: #342b23; color: #ffd2a8; border-color: #604632; }
QLabel#captureStatus { background: #202b3a; color: #bdccdd; padding: 8px 10px;
                       border: 1px solid #344358; border-radius: 8px; }
QLabel#captureStatus[active="true"] { background: #172d2b; color: #9be4cd; border-color: #2a4e48; }
QTabBar#controlModes::tab { background: #18212d; border: 1px solid #2b384a; border-radius: 8px;
                           padding: 8px 10px; margin: 0 2px; color: #bdccdd; }
QTabBar#controlModes::tab:selected { background: #49332d; border-color: #ae785b; color: #ffe1ce; }
QTabBar#controlModes::tab:focus { border-color: #ffae80; }
QSpinBox { background: #202b3a; border: 1px solid #344358; border-radius: 7px; padding: 4px 7px; }
QSpinBox:focus { border-color: #ffae80; }
QSpinBox:disabled, QCheckBox:disabled { color: #8998a9; }
QPushButton { background: #232e3e; border: 1px solid #344358; border-radius: 9px;
              padding: 7px 11px; font-weight: 600; }
QPushButton:hover { background: #2d3b50; border-color: #506079; }
QPushButton:pressed { background: #151c28; }
QPushButton:focus { border-color: #ffad80; }
QPushButton:disabled { background: #202a38; color: #8391a4; border-color: #2f3b4d; }
QPushButton#follow:checked { background: #283c49; color: #d8eff5; border-color: #456271; }
QPushButton#keycap { background: #202b3a; border-color: #364457; padding: 0; font-weight: 500; }
QPushButton#keycap:hover { background: #2d3b4f; }
QPushButton#keycap:pressed, QPushButton#keycap[active="true"] {
    background: #49332d; border-color: #ffad80; color: #ffe1ce;
}
QPushButton#keycap:disabled { color: #718197; border-color: #2e3a4a; }
QPushButton#danceOption { background: #202a37; padding: 0; border-color: #303e51; }
QPushButton#danceOption:hover { background: #2c394b; border-color: #4e6078; }
QPushButton#danceOption:checked { background: #362b2b; border-color: #ae785b; }
QPushButton#danceOption:disabled { color: #8998a9; }
QPushButton#playDance, QPushButton#captureAction { color: #201817; background: #ffae80; border: 1px solid #ffb791;
                        padding: 9px 12px; font-size: 14px; font-weight: 700; }
QPushButton#playDance:hover, QPushButton#captureAction:hover { background: #ffc29d; }
QPushButton#playDance:pressed, QPushButton#captureAction:pressed { background: #ef975f; }
QPushButton#playDance:focus, QPushButton#captureAction:focus { border-color: #fff0e7; }
QPushButton#playDance:disabled, QPushButton#captureAction:disabled {
    color: #a38372; background: #453128; border-color: #5c4035;
}
QSlider::groove:horizontal { height: 4px; background: #344357; border-radius: 2px; }
QSlider::sub-page:horizontal { background: #df9269; border-radius: 2px; }
QSlider::handle:horizontal { width: 15px; height: 15px; margin: -6px 0;
                             background: #ffbb94; border: 1px solid #f3a97f; border-radius: 8px; }
QSlider::handle:horizontal:hover { background: #ffdfc9; }
QProgressBar { border: none; background: #2f3d50; border-radius: 2px; }
QProgressBar::chunk { background: #ffae80; border-radius: 2px; }
QToolTip { color: #f0f4fa; background-color: #243145; border: 1px solid #41536a; padding: 6px; }
QScrollBar:vertical { background: #10151e; width: 8px; margin: 2px 0; }
QScrollBar::handle:vertical { background: #45566c; min-height: 24px; border-radius: 4px; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
"""
