"""图像对齐模块 - 基于人脸关键点的相似变换对齐
人脸的 5 个关键点布局（InsightFace）:
    0: 左眼中心
    1: 右眼中心
    2: 鼻尖
    3: 左嘴角
    4: 右嘴角
"""

from dataclasses import dataclass

import cv2
import numpy as np
from loguru import logger

# ---- 工具函数 -----------------------------------------------------------

def _to_2d(kps: np.ndarray) -> np.ndarray:
    if kps.ndim == 3:
        kps = kps.reshape(-1, 2)
    if kps.shape[1] >= 3:
        kps = kps[:, :2]
    return kps

# ---- 数据结构 -----------------------------------------------------------

@dataclass
class AlignConfig:
    """对齐参数（归一化坐标，相对于输出尺寸）"""
    desire_left_eye: tuple[float, float] = (0.45, 0.42)   # 左眼在输出画面中的归一化位置
    desire_right_eye: tuple[float, float] = (0.55, 0.42)  # 右眼在输出画面中的归一化位置
    desire_face_size_ratio: float = 0.22                   # 面部高度占输出高度的比例

    @property
    def eye_distance(self) -> float:
        dx = self.desire_right_eye[0] - self.desire_left_eye[0]
        dy = self.desire_right_eye[1] - self.desire_left_eye[1]
        return np.sqrt(dx * dx + dy * dy)


@dataclass
class AlignResult:
    aligned_image: np.ndarray     # 对齐并裁剪后的图像 (BGR)
    transform_matrix: np.ndarray  # 2×3 仿射矩阵


# ---- 主类 ---------------------------------------------------------------

class ImageAligner:
    """基于 5 关键点的面部对齐器"""

    def __init__(self, out_size: tuple[int, int] = (1080, 1080)):
        self.out_w, self.out_h = out_size
        self.cfg = AlignConfig()
        self._reference_kps: np.ndarray | None = None  # 归一化参考点 (5,2)，值域 0~1

    # ── 公开接口 ────────────────────────────────────────────────────────

    def compute_reference(self, kps_list: list[np.ndarray]) -> np.ndarray:
        """从所有成功检测的 5 关键点计算归一化参考点 (值域 0~1)。"""
        eye_gap = abs(self.cfg.desire_right_eye[0] - self.cfg.desire_left_eye[0])
        tgt_eye_center = np.array([
            (self.cfg.desire_left_eye[0] + self.cfg.desire_right_eye[0]) / 2,
            (self.cfg.desire_left_eye[1] + self.cfg.desire_right_eye[1]) / 2,
        ])

        normalized = []
        for kps in kps_list:
            kps2 = _to_2d(kps)
            left_eye = kps2[0]
            right_eye = kps2[1]
            eye_dist = np.linalg.norm(right_eye - left_eye)
            if eye_dist < 5:
                continue
            norm_kps = kps2 / eye_dist       # 眼距 → 1
            norm_kps -= norm_kps[2]           # 鼻尖 → 原点
            normalized.append(norm_kps)

        if not normalized:
            raise ValueError("无可用的关键点数据")

        median_norm = np.median(np.stack(normalized), axis=0)
        cur_eye_center = (median_norm[0] + median_norm[1]) / 2

        # → 目标归一化坐标
        ref = median_norm * eye_gap + tgt_eye_center - cur_eye_center * eye_gap
        self._reference_kps = ref.astype(np.float32)
        logger.info(f"归一化参考点计算完成  共 {len(normalized)} 个样本")
        return self._reference_kps

    def align(self, image: np.ndarray, kps: np.ndarray) -> AlignResult:
        """对齐一张图：原图坐标系上 warp → resize 到输出尺寸，保留全部背景"""
        if self._reference_kps is None:
            raise RuntimeError("请先调用 compute_reference()")

        kps2 = _to_2d(kps).astype(np.float32)
        h, w = image.shape[:2]

        # 归一化参考 → 当前图尺寸的绝对坐标
        ref_abs = self._reference_kps.copy()
        ref_abs[:, 0] *= w
        ref_abs[:, 1] *= h

        M = self._estimate_similarity(kps2, ref_abs)

        # 在原图尺寸上 warp，边缘超出原图的填黑
        aligned = cv2.warpAffine(
            image, M, (w, h),
            flags=cv2.INTER_CUBIC,
            borderMode=cv2.BORDER_CONSTANT,
            borderValue=(0, 0, 0),
        )

        # 按比例缩放，保持宽高比，空余填黑
        scale = min(self.out_w / w, self.out_h / h)
        new_w, new_h = int(w * scale), int(h * scale)
        scaled = cv2.resize(aligned, (new_w, new_h),
                            interpolation=cv2.INTER_AREA)

        canvas = np.zeros((self.out_h, self.out_w, 3), dtype=np.uint8)
        y_off = (self.out_h - new_h) // 2
        x_off = (self.out_w - new_w) // 2
        canvas[y_off:y_off + new_h, x_off:x_off + new_w] = scaled

        return AlignResult(aligned_image=canvas, transform_matrix=M)

    # ── 内部方法 ────────────────────────────────────────────────────────

    def _estimate_similarity(self, src: np.ndarray, dst: np.ndarray) -> np.ndarray:
        """用 5 对关键点估计带旋转/缩放的相似变换 (2×3)"""
        # 去中心化
        src_mean = src.mean(axis=0)
        dst_mean = dst.mean(axis=0)
        src_c = src - src_mean
        dst_c = dst - dst_mean

        # 缩放
        src_std = np.sqrt(np.mean(np.sum(src_c ** 2, axis=1)))
        dst_std = np.sqrt(np.mean(np.sum(dst_c ** 2, axis=1)))
        scale = dst_std / src_std if src_std > 1e-6 else 1.0

        # 旋转（SVD）
        H = src_c.T @ dst_c
        U, _, Vt = np.linalg.svd(H)
        R = Vt.T @ U.T
        if np.linalg.det(R) < 0:
            Vt[-1, :] *= -1
            R = Vt.T @ U.T

        # 平移
        t = dst_mean - scale * R @ src_mean

        M = np.zeros((2, 3), dtype=np.float32)
        M[:, :2] = scale * R
        M[:, 2] = t
        return M
