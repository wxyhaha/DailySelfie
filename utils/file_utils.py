"""文件操作工具"""

from pathlib import Path

import cv2
import numpy as np

# 支持的图片格式
IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".tiff", ".tif"}


def scan_images(directory: Path, recursive: bool = True) -> list[Path]:
    """
    扫描目录中的图片文件

    Args:
        directory: 扫描目录
        recursive: 是否递归扫描子目录

    Returns:
        图片文件路径列表
    """
    if not directory.exists():
        raise FileNotFoundError(f"目录不存在: {directory}")

    images = []
    pattern = "**/*" if recursive else "*"

    for path in directory.rglob("*") if recursive else directory.glob("*"):
        if path.is_file() and path.suffix.lower() in IMAGE_EXTENSIONS:
            images.append(path)

    return sorted(images)


def imread(path: Path) -> np.ndarray | None:
    """
    读取图片，支持中文路径

    cv2.imread 不支持 Windows 上的中文路径，
    用 np.fromfile + cv2.imdecode 绕过。
    """
    try:
        data = np.fromfile(str(path), dtype=np.uint8)
        img = cv2.imdecode(data, cv2.IMREAD_COLOR)
        return img
    except Exception:
        return None


def ensure_directory(path: Path) -> Path:
    """确保目录存在，不存在则创建"""
    path.mkdir(parents=True, exist_ok=True)
    return path
