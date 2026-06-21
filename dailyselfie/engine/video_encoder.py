"""视频编码模块"""

from pathlib import Path

import cv2
import numpy as np
from loguru import logger


class VideoEncoder:
    """MP4 视频编码器"""

    # 常用编码器配置
    CODECS = {
        "mp4v": cv2.VideoWriter_fourcc(*"mp4v"),
        "avc1": cv2.VideoWriter_fourcc(*"avc1"),
        "H264": cv2.VideoWriter_fourcc(*"H264"),
        "XVID": cv2.VideoWriter_fourcc(*"XVID"),
    }

    def __init__(
        self,
        output_path: Path,
        fps: int = 30,
        codec: str = "mp4v",
    ):
        """
        Args:
            output_path: 输出文件路径
            fps: 帧率
            codec: 编码器
        """
        self.output_path = output_path
        self.fps = fps
        self.codec = codec
        self.writer: cv2.VideoWriter | None = None
        self.frame_size: tuple[int, int] | None = None
        self.frame_count = 0

    def _get_fourcc(self) -> int:
        """获取编码器 FourCC"""
        return self.CODECS.get(self.codec, self.CODECS["mp4v"])

    def open(self, width: int, height: int) -> None:
        """
        打开视频写入器

        Args:
            width: 帧宽度
            height: 帧高度
        """
        self.frame_size = (width, height)
        fourcc = self._get_fourcc()

        self.output_path.parent.mkdir(parents=True, exist_ok=True)

        self.writer = cv2.VideoWriter(
            str(self.output_path),
            fourcc,
            self.fps,
            self.frame_size,
        )

        if not self.writer.isOpened():
            raise RuntimeError(f"无法创建视频文件: {self.output_path}")

        logger.info(f"视频写入器已打开: {self.output_path} ({width}x{height} @ {self.fps}fps)")

    def write_frame(self, frame: np.ndarray) -> None:
        """
        写入一帧

        Args:
            frame: BGR 格式图像
        """
        if self.writer is None:
            raise RuntimeError("视频写入器未打开")

        # 检查尺寸
        h, w = frame.shape[:2]
        if (w, h) != self.frame_size:
            frame = cv2.resize(frame, self.frame_size, interpolation=cv2.INTER_LINEAR)

        self.writer.write(frame)
        self.frame_count += 1

    def close(self) -> None:
        """关闭视频写入器"""
        if self.writer is not None:
            self.writer.release()
            self.writer = None
            logger.info(f"视频写入完成，共 {self.frame_count} 帧")

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()
        return False

    @property
    def is_open(self) -> bool:
        """检查写入器是否打开"""
        return self.writer is not None and self.writer.isOpened()
