"""DailySelfie - 成长视频制作工具"""

import sys
from pathlib import Path

from PySide6.QtWidgets import QApplication
from loguru import logger

from ui.main_window import MainWindow
from utils.logger import setup_logger


def main():
    """程序入口"""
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
