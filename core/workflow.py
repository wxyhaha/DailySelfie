"""工作流调度模块"""

from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Callable

import numpy as np
from loguru import logger

from core.config import Config
from engine.exif_parser import PhotoMeta, parse_photos
from engine.face_detector import InsightFaceDetector, FaceDetection
from engine.image_aligner import ImageAligner
from engine.video_encoder import VideoEncoder
from utils.file_utils import scan_images, imread


class WorkflowStage(Enum):
    """工作流阶段"""
    IDLE = "idle"
    SCANNING = "scanning"
    PARSING_EXIF = "parsing_exif"
    DETECTING_FACES = "detecting_faces"
    COMPUTING_REFERENCE = "computing_reference"
    ALIGNING = "aligning"
    ENCODING = "encoding"
    COMPLETED = "completed"
    ERROR = "error"


@dataclass
class ProgressInfo:
    """进度信息"""
    stage: WorkflowStage
    current: int
    total: int
    message: str = ""
    error: str | None = None

    @property
    def percent(self) -> float:
        if self.total == 0:
            return 0.0
        return (self.current / self.total) * 100


# 进度回调类型
ProgressCallback = Callable[[ProgressInfo], None]


class Workflow:
    """处理工作流调度器"""

    def __init__(self, config: Config):
        self.config = config
        self.detector = InsightFaceDetector(det_size=config.det_size)
        self.aligner = ImageAligner(
            out_size=(config.output_width, config.output_height)
        )
        self._is_running = False
        self._should_stop = False

    def stop(self) -> None:
        """请求停止处理"""
        self._should_stop = True
        logger.info("收到停止请求")

    @property
    def is_running(self) -> bool:
        return self._is_running

    def run(self, progress_callback: ProgressCallback | None = None) -> Path:
        """执行完整工作流"""
        self._is_running = True
        self._should_stop = False

        def notify(info: ProgressInfo):
            if progress_callback:
                progress_callback(info)
            logger.info(f"[{info.stage.value}] {info.percent:.1f}% - {info.message}")

        try:
            # 1. 扫描图片
            notify(ProgressInfo(WorkflowStage.SCANNING, 0, 0, "正在扫描图片..."))
            image_paths = scan_images(self.config.input_dir)
            if not image_paths:
                raise ValueError("未找到图片文件")
            notify(ProgressInfo(WorkflowStage.SCANNING, 1, 1,
                                f"找到 {len(image_paths)} 张图片"))

            # 2. 解析 EXIF + 排序
            notify(ProgressInfo(WorkflowStage.PARSING_EXIF, 0, len(image_paths),
                                "正在解析拍摄时间..."))
            photos = parse_photos(image_paths)
            notify(ProgressInfo(WorkflowStage.PARSING_EXIF, len(photos), len(photos),
                                "时间解析完成"))

            # 3. 人脸检测
            notify(ProgressInfo(WorkflowStage.DETECTING_FACES, 0, len(photos),
                                "正在检测人脸..."))
            detections = self._detect_faces(photos, notify)

            # 4. 收集 5 关键点 → 计算参考
            notify(ProgressInfo(WorkflowStage.COMPUTING_REFERENCE, 0, 1,
                                "正在计算对齐参考..."))
            kps_5_list = [d.keypoints.copy() for d in detections if d is not None]

            if len(kps_5_list) < 2:
                raise ValueError(f"有效人脸检测不足（{len(kps_5_list)}），无法生成视频")

            self.aligner.compute_reference(kps_5_list)
            notify(ProgressInfo(WorkflowStage.COMPUTING_REFERENCE, 1, 1,
                                "参考点计算完成"))

            # 5. 对齐 + 编码（一步完成）
            output_path = self.config.output_path or (
                self.config.input_dir / "output.mp4")
            notify(ProgressInfo(WorkflowStage.ENCODING, 0, len(photos),
                                "正在生成视频..."))

            self._align_and_encode(photos, detections, output_path, notify)

            notify(ProgressInfo(WorkflowStage.COMPLETED, len(photos), len(photos),
                                f"视频已生成: {output_path}"))
            return output_path

        except Exception as e:
            logger.exception("工作流执行失败")
            if progress_callback:
                progress_callback(ProgressInfo(
                    WorkflowStage.ERROR, 0, 0, "处理失败", error=str(e)
                ))
            raise
        finally:
            self._is_running = False

    # ── 内部 ────────────────────────────────────────────────────────────

    def _detect_faces(
        self, photos: list[PhotoMeta], notify: ProgressCallback,
    ) -> list[FaceDetection | None]:
        """批量检测人脸"""
        results: list[FaceDetection | None] = []
        total = len(photos)

        for i, photo in enumerate(photos):
            if self._should_stop:
                raise InterruptedError("用户取消处理")

            try:
                image = imread(photo.path)
                if image is None:
                    logger.warning(f"无法读取图片: {photo.path}")
                    results.append(None)
                    continue

                detection = self.detector.detect_best_face(
                    image, min_confidence=self.config.min_confidence)
                results.append(detection)

            except Exception as e:
                import traceback
                logger.warning(f"人脸检测失败 {photo.path}: {e}")
                logger.warning(traceback.format_exc())
                results.append(None)

            notify(ProgressInfo(WorkflowStage.DETECTING_FACES, i + 1, total,
                                f"检测人脸 {i + 1}/{total}"))

        success = sum(1 for r in results if r is not None)
        logger.info(f"人脸检测完成: {success}/{total} 成功")

        if success == 0:
            raise ValueError("所有照片均未检测到人脸")

        return results

    def _align_and_encode(
        self,
        photos: list[PhotoMeta],
        detections: list[FaceDetection | None],
        output_path: Path,
        notify: ProgressCallback,
    ) -> None:
        """对齐 + 编码视频"""
        total = len(photos)
        out_w = self.config.output_width
        out_h = self.config.output_height

        encoder = VideoEncoder(
            output_path=output_path,
            fps=self.config.fps,
            codec=self.config.codec,
        )
        encoder.open(out_w, out_h)

        try:
            processed = 0
            for i, (photo, detection) in enumerate(zip(photos, detections)):
                if self._should_stop:
                    raise InterruptedError("用户取消处理")

                if detection is None:
                    logger.debug(f"跳过无人脸帧: {photo.path}")
                    continue

                try:
                    image = imread(photo.path)
                    if image is None:
                        continue

                    # 一条龙：对齐 → 缩放到输出尺寸
                    result = self.aligner.align(image, detection.keypoints)
                    encoder.write_frame(result.aligned_image)
                    processed += 1

                except Exception as e:
                    logger.warning(f"处理帧失败 {photo.path}: {e}")
                    if not self.config.skip_failed:
                        raise

                if processed % 10 == 0:
                    notify(ProgressInfo(WorkflowStage.ENCODING, i + 1, total,
                                        f"已处理 {i + 1}/{total}"))

            notify(ProgressInfo(WorkflowStage.ENCODING, total, total,
                                f"编码完成，共写入 {processed} 帧"))

        finally:
            encoder.close()
