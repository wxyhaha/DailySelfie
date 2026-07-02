"""人脸检测模块 - 基于 InsightFace"""

from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np
from insightface.app import FaceAnalysis
from loguru import logger


@dataclass
class FaceDetection:
    """人脸检测结果"""
    bbox: np.ndarray          # 边界框 [x1, y1, x2, y2]
    keypoints: np.ndarray     # 关键点 (5, 2) 或 (106, 2)
    landmark_2d_106: np.ndarray  # 106 个 2D 关键点
    confidence: float         # 检测置信度


class InsightFaceDetector:
    """基于 InsightFace 的人脸检测器"""

    def __init__(self, det_size: tuple[int, int] = (640, 640)):
        """
        初始化检测器

        Args:
            det_size: 检测输入尺寸
        """
        self.det_size = det_size
        self.app = None

    def _init_model(self) -> None:
        """延迟初始化模型（首次使用时加载）"""
        if self.app is None:
            logger.info("正在加载 InsightFace 模型...")
            self.app = FaceAnalysis(
                name="buffalo_l",
                providers=["CPUExecutionProvider"],
            )
            self.app.prepare(ctx_id=0, det_size=self.det_size)
            logger.info("InsightFace 模型加载完成")

    def detect(self, image: np.ndarray) -> list[FaceDetection]:
        """
        检测图像中的人脸
        """
        self._init_model()

        faces = self.app.get(image)
        results = []

        for face in faces:
            # InsightFace 有时代回 None 的 kps
            kps = getattr(face, "kps", None)
            if kps is None:
                continue

            landmark_2d = getattr(face, "landmark_2d_106", None)
            if landmark_2d is None:
                landmark_2d = kps

            results.append(FaceDetection(
                bbox=face.bbox,
                keypoints=kps,
                landmark_2d_106=landmark_2d,
                confidence=float(getattr(face, "det_score", 0.5)),
            ))

        return results

    def detect_from_file(self, image_path: Path) -> list[FaceDetection]:
        """
        从文件检测人脸

        Args:
            image_path: 图片文件路径

        Returns:
            检测结果列表
        """
        from utils.file_utils import imread
        image = imread(image_path)
        if image is None:
            logger.warning(f"无法读取图片: {image_path}")
            return []

        return self.detect(image)

    def detect_best_face(self, image: np.ndarray, min_confidence: float = 0.5) -> FaceDetection | None:
        """
        检测并返回置信度最高的人脸

        Args:
            image: BGR 格式图像
            min_confidence: 最小置信度阈值

        Returns:
            最佳人脸检测结果，无符合条件的返回 None
        """
        faces = self.detect(image)

        # 过滤低置信度
        valid_faces = [f for f in faces if f.confidence >= min_confidence]

        if not valid_faces:
            return None

        # 返回置信度最高的
        return max(valid_faces, key=lambda f: f.confidence)
