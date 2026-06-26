"""日志配置模块"""

import sys
from pathlib import Path

from loguru import logger


def setup_logger(log_dir: Path | None = None) -> None:
    """配置日志输出"""
    # 移除默认处理器
    logger.remove()

    # 控制台输出（--noconsole 模式下 sys.stderr 为 None，跳过）
    if sys.stderr is not None:
        logger.add(
            sys.stderr,
            format="<green>{time:HH:mm:ss}</green> | <level>{level: <8}</level> | {message}",
            level="INFO",
        )

    # 文件输出
    if log_dir:
        log_dir.mkdir(parents=True, exist_ok=True)
        logger.add(
            log_dir / "app.log",
            rotation="10 MB",
            retention="7 days",
            format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {module}:{line} | {message}",
            level="DEBUG",
        )


# 全局 logger 实例
__all__ = ["logger", "setup_logger"]
