"""图像裁剪模块"""

import cv2
import numpy as np
from loguru import logger


class ImageCropper:
    """以人脸为中心的统一裁剪器"""

    def __init__(self, output_size: tuple[int, int] = (512, 512)):
        """
        Args:
            output_size: 输出尺寸 (宽, 高)
        """
        self.output_size = output_size

    def crop_centered_on_face(
        self,
        image: np.ndarray,
        face_center: np.ndarray,
        scale: float = 1.5,
    ) -> np.ndarray:
        """
        以人脸为中心裁剪图像

        Args:
            image: 输入图像
            face_center: 人脸中心坐标 [x, y]
            scale: 裁剪区域相对于人脸大小的缩放因子

        Returns:
            裁剪后的图像
        """
        h, w = image.shape[:2]
        out_w, out_h = self.output_size

        # 计算裁剪区域大小
        crop_size = max(out_w, out_h)
        half_crop = crop_size // 2

        # 计算裁剪中心
        cx, cy = int(face_center[0]), int(face_center[1])

        # 计算裁剪边界（带边界检查）
        x1 = max(0, cx - half_crop)
        y1 = max(0, cy - half_crop)
        x2 = min(w, cx + half_crop)
        y2 = min(h, cy + half_crop)

        # 调整边界以保持裁剪大小
        if x2 - x1 < crop_size:
            if x1 == 0:
                x2 = min(w, crop_size)
            else:
                x1 = max(0, w - crop_size)

        if y2 - y1 < crop_size:
            if y1 == 0:
                y2 = min(h, crop_size)
            else:
                y1 = max(0, h - crop_size)

        # 裁剪
        cropped = image[y1:y2, x1:x2]

        # 缩放到目标尺寸
        resized = cv2.resize(cropped, self.output_size, interpolation=cv2.INTER_LINEAR)

        return resized

    def crop_fixed_region(
        self,
        image: np.ndarray,
        landmarks: np.ndarray,
    ) -> np.ndarray:
        """
        基于关键点计算固定裁剪区域

        Args:
            image: 输入图像
            landmarks: 106 个关键点

        Returns:
            裁剪后的图像
        """
        h, w = image.shape[:2]
        out_w, out_h = self.output_size

        # 计算人脸边界框
        x_min = np.min(landmarks[:, 0])
        x_max = np.max(landmarks[:, 0])
        y_min = np.min(landmarks[:, 1])
        y_max = np.max(landmarks[:, 1])

        # 人脸中心
        face_cx = (x_min + x_max) / 2
        face_cy = (y_min + y_max) / 2

        # 人脸大小
        face_w = x_max - x_min
        face_h = y_max - y_min

        # 扩展裁剪区域（包含额头和下巴）
        expand_factor = 2.0
        crop_w = int(face_w * expand_factor)
        crop_h = int(face_h * expand_factor)

        # 确保裁剪区域不小于输出尺寸
        crop_w = max(crop_w, out_w)
        crop_h = max(crop_h, out_h)

        # 使用正方形裁剪区域
        crop_size = max(crop_w, crop_h)
        half_crop = crop_size // 2

        # 裁剪中心（稍微上移，包含额头）
        cy_offset = int(face_h * 0.1)
        cx = int(face_cx)
        cy = int(face_cy) - cy_offset

        # 计算边界
        x1 = max(0, cx - half_crop)
        y1 = max(0, cy - half_crop)
        x2 = min(w, cx + half_crop)
        y2 = min(h, cy + half_crop)

        # 调整边界
        if x2 - x1 < crop_size:
            if x1 == 0:
                x2 = min(w, crop_size)
            else:
                x1 = max(0, w - crop_size)

        if y2 - y1 < crop_size:
            if y1 == 0:
                y2 = min(h, crop_size)
            else:
                y1 = max(0, h - crop_size)

        # 裁剪
        cropped = image[y1:y2, x1:x2]

        # 缩放
        resized = cv2.resize(cropped, self.output_size, interpolation=cv2.INTER_LINEAR)

        return resized
