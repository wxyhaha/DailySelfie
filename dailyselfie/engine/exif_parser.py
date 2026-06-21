"""EXIF 元数据解析模块"""

import re
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

import exifread
from loguru import logger


@dataclass
class PhotoMeta:
    """照片元数据"""
    path: Path
    timestamp: datetime
    width: int = 0
    height: int = 0


# 文件名时间格式模式
FILENAME_PATTERNS = [
    # IMG_20220702_114003.jpg
    (r"(\d{4})(\d{2})(\d{2})_(\d{2})(\d{2})(\d{2})", "%Y%m%d_%H%M%S"),
    # 2022-07-02_11-40-03.jpg
    (r"(\d{4})-(\d{2})-(\d{2})_(\d{2})-(\d{2})-(\d{2})", "%Y-%m-%d_%H-%M-%S"),
    # 20220702114003.jpg
    (r"^(\d{4})(\d{2})(\d{2})(\d{2})(\d{2})(\d{2})", "%Y%m%d%H%M%S"),
]


def parse_filename_time(filename: str) -> datetime | None:
    """
    从文件名解析时间

    Args:
        filename: 文件名（不含路径）

    Returns:
        解析到的时间，失败返回 None
    """
    stem = Path(filename).stem

    for pattern, _ in FILENAME_PATTERNS:
        match = re.search(pattern, stem)
        if match:
            try:
                groups = match.groups()
                if len(groups) == 6:
                    year, month, day, hour, minute, second = map(int, groups)
                    return datetime(year, month, day, hour, minute, second)
            except ValueError:
                continue

    return None


def parse_exif_time(image_path: Path) -> datetime | None:
    """
    从 EXIF 数据解析拍摄时间

    Args:
        image_path: 图片文件路径

    Returns:
        拍摄时间，失败返回 None
    """
    try:
        with open(image_path, "rb") as f:
            tags = exifread.process_file(f, details=False)

        # 尝试多个 EXIF 时间标签
        time_tags = [
            "EXIF DateTimeOriginal",
            "EXIF DateTimeDigitized",
            "Image DateTime",
        ]

        for tag in time_tags:
            if tag in tags:
                time_str = str(tags[tag])
                try:
                    return datetime.strptime(time_str, "%Y:%m:%d %H:%M:%S")
                except ValueError:
                    continue

    except Exception as e:
        logger.debug(f"读取 EXIF 失败 {image_path}: {e}")

    return None


def get_photo_time(image_path: Path) -> datetime:
    """
    获取照片拍摄时间（优先 EXIF，回退文件名，最后用文件修改时间）

    Args:
        image_path: 图片文件路径

    Returns:
        拍摄时间
    """
    # 1. 尝试 EXIF
    exif_time = parse_exif_time(image_path)
    if exif_time:
        return exif_time

    # 2. 尝试文件名
    filename_time = parse_filename_time(image_path.name)
    if filename_time:
        return filename_time

    # 3. 使用文件修改时间
    mtime = image_path.stat().st_mtime
    return datetime.fromtimestamp(mtime)


def parse_photos(image_paths: list[Path]) -> list[PhotoMeta]:
    """
    解析照片列表，提取元数据并按时间排序

    Args:
        image_paths: 图片路径列表

    Returns:
        按时间排序的 PhotoMeta 列表
    """
    photos = []

    for path in image_paths:
        try:
            timestamp = get_photo_time(path)

            # 尝试读取图片尺寸
            from utils.file_utils import imread
            img = imread(path)
            h, w = img.shape[:2] if img is not None else (0, 0)

            photos.append(PhotoMeta(
                path=path,
                timestamp=timestamp,
                width=w,
                height=h,
            ))
        except Exception as e:
            logger.warning(f"解析照片失败 {path}: {e}")

    # 按时间排序
    photos.sort(key=lambda p: p.timestamp)
    logger.info(f"成功解析 {len(photos)} 张照片")

    return photos
