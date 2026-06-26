"""DailySelfie - 成长视频制作工具"""

import sys
from pathlib import Path
import shutil

from PySide6.QtWidgets import QApplication
from loguru import logger

from ui.main_window import MainWindow
from utils.logger import setup_logger


def ensure_insightface_models():
    """确保 InsightFace 模型存在（首次运行从打包目录复制）"""
    target_dir = Path.home() / ".insightface" / "models" / "buffalo_l"
    if target_dir.exists():
        return

    # 查找打包的模型目录
    bundle_dir = Path(sys._MEIPASS) if getattr(sys, "frozen", False) else Path(__file__).parent
    bundle_model = bundle_dir / ".insightface" / "models" / "buffalo_l"

    if bundle_model.exists():
        logger.info("正在复制 InsightFace 模型...")
        target_dir.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(bundle_model, target_dir, dirs_exist_ok=True)
        logger.info("InsightFace 模型复制完成")


def main():
    """程序入口"""
    ensure_insightface_models()
    # 配置日志
    log_dir = Path.home() / ".dailyselfie" / "logs"
    setup_logger(log_dir)
    logger.info("DailySelfie 启动")

    # 创建应用
    app = QApplication(sys.argv)
    app.setApplicationName("DailySelfie")
    app.setApplicationVersion("0.1.0")

    # 创建主窗口
    window = MainWindow()
    window.show()

    # 运行事件循环
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
