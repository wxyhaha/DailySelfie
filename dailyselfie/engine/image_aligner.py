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
    """对齐参数"""
    desire_left_eye: tuple[float, float] = (0.35, 0.40)   # 左眼在输出画面中的归一化位置
    desire_right_eye: tuple[float, float] = (0.65, 0.40)  # 右眼在输出画面中的归一化位置
    desire_face_size_ratio: float = 0.55                   # 面部高度占输出高度的比例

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

    def __init__(self, out_size: tuple[int, int] = (512, 512)):
        self.out_w, self.out_h = out_size
        self.cfg = AlignConfig()
        self._reference_kps: np.ndarray | None = None  # 目标空间中的 5 个参考点

    # ── 公开接口 ────────────────────────────────────────────────────────

    def compute_reference(self, kps_list: list[np.ndarray]) -> np.ndarray:
        """从所有成功检测的 5 关键点计算 Eye-in-the-Sky 参考。

        kps_list 中每个元素 shape (5,2)。
        返回 5×2 参考点（输出坐标系）。
        """
        # 先归一化眼距再取中位数，避免不同分辨率的影响
        normalized = []
        for kps in kps_list:
            kps2 = _to_2d(kps)
            left_eye = kps2[0]
            right_eye = kps2[1]
            eye_dist = np.linalg.norm(right_eye - left_eye)
            if eye_dist < 5:
                continue
            norm_kps = kps2 / eye_dist            # 缩放
            norm_kps -= norm_kps[2]                # 以鼻尖为原点
            normalized.append(norm_kps)

        if not normalized:
            raise ValueError("无可用的关键点数据")

        median_norm = np.median(np.stack(normalized), axis=0)

        # 将中位数映射回输出坐标：眼距 = desire_eye_distance * out_w
        want_eye_dist = self.cfg.eye_distance * self.out_w
        ref = median_norm * want_eye_dist

        # 把鼻尖放到画面中心偏上（desire 眼位已经暗示了位置）
        # 计算当前左/右眼中心
        le = ref[0]
        re = ref[1]
        eye_center = (le + re) / 2

        # 目标眼中心位置 (归一化)
        tgt_le = np.array([self.cfg.desire_left_eye[0] * self.out_w,
                           self.cfg.desire_left_eye[1] * self.out_h])
        tgt_re = np.array([self.cfg.desire_right_eye[0] * self.out_w,
                           self.cfg.desire_right_eye[1] * self.out_h])
        tgt_eye_center = (tgt_le + tgt_re) / 2

        shift = tgt_eye_center - eye_center
        ref += shift

        self._reference_kps = ref.astype(np.float32)
        logger.info(f"对齐参考点计算完成  共 {len(normalized)} 个样本")
        return self._reference_kps

    def align(self, image: np.ndarray, kps: np.ndarray) -> AlignResult:
        """对齐 + 裁剪，一步输出最终帧"""
        if self._reference_kps is None:
            raise RuntimeError("请先调用 compute_reference()")

        kps2 = _to_2d(kps).astype(np.float32)

        # 1. 计算相似变换（源 → 参考）
        M = self._estimate_similarity(kps2, self._reference_kps)

        # 2. 应用仿射变换，输出直接缩放到最终尺寸
        aligned = cv2.warpAffine(
            image, M, (self.out_w, self.out_h),
            flags=cv2.INTER_CUBIC,
            borderMode=cv2.BORDER_REPLICATE,
        )

        return AlignResult(aligned_image=aligned, transform_matrix=M)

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
