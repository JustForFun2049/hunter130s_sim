"""Launch the interactive Hunter130S demonstration."""

import logging
from argparse import ArgumentParser
from pathlib import Path

from PySide6.QtGui import QColor, QFont, QFontDatabase, QPalette, QSurfaceFormat
from PySide6.QtWidgets import QApplication, QMessageBox

from .assets import DEFAULT_DEPLOY, PROJECT_ROOT, DeployAssets
from .simulation import Simulation
from .theme import STYLESHEET
from .window import MainWindow

LOGGER = logging.getLogger(__name__)


def configure_opengl() -> None:
    surface = QSurfaceFormat()
    surface.setRenderableType(QSurfaceFormat.RenderableType.OpenGL)
    surface.setVersion(3, 3)
    surface.setProfile(QSurfaceFormat.OpenGLContextProfile.CompatibilityProfile)
    # MuJoCo uses OpenGL display lists. Keep them available on Windows.
    surface.setOption(QSurfaceFormat.FormatOption.DeprecatedFunctions)
    surface.setDepthBufferSize(24)
    surface.setSamples(0)
    QSurfaceFormat.setDefaultFormat(surface)


def main() -> int:
    parser = ArgumentParser(
        prog="hunter130s_sim", description="Hunter130S MuJoCo 交互仿真展示"
    )
    parser.add_argument(
        "--deploy",
        type=Path,
        default=DEFAULT_DEPLOY,
        help="hunter_deploy 仓库路径，默认使用随包资源",
    )
    args = parser.parse_args()

    configure_opengl()
    app = QApplication([])
    app.setApplicationName("Hunter130S")
    app.setStyle("Fusion")
    for font_file in (PROJECT_ROOT / "assets/fonts").glob("NotoSansCJK-*.ttc"):
        QFontDatabase.addApplicationFont(str(font_file))
    if "Noto Sans CJK SC" in QFontDatabase.families():
        app.setFont(QFont("Noto Sans CJK SC", 10))
    palette = app.palette()
    for role, color in (
        (QPalette.ColorRole.Window, "#10151e"),
        (QPalette.ColorRole.Base, "#18212d"),
        (QPalette.ColorRole.Text, "#e8eef6"),
        (QPalette.ColorRole.WindowText, "#e8eef6"),
        (QPalette.ColorRole.Button, "#232e3e"),
        (QPalette.ColorRole.ButtonText, "#e8eef6"),
    ):
        palette.setColor(role, QColor(color))
    app.setPalette(palette)
    app.setStyleSheet(STYLESHEET)

    deploy = args.deploy.expanduser().resolve()
    try:
        simulation = Simulation(DeployAssets(deploy))
    except Exception as error:
        detail = f"请检查 Hunter130S 模型和策略文件。\n\n{deploy}\n{error}"
        LOGGER.exception("Hunter130S 模型加载失败")
        QMessageBox.critical(None, "无法加载 Hunter130S", detail)
        return 1
    window = MainWindow(simulation)
    window.show()
    result = app.exec()
    return 1 if window.render_error else result


if __name__ == "__main__":
    raise SystemExit(main())
