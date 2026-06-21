"""主窗口模块"""

from pathlib import Path

from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtWidgets import (
    QMainWindow,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QPushButton,
    QLabel,
    QFileDialog,
    QSpinBox,
    QDoubleSpinBox,
    QCheckBox,
    QGroupBox,
    QComboBox,
)
from PySide6.QtGui import QCursor

from core.config import Config
from core.workflow import Workflow, ProgressInfo, WorkflowStage


class WorkerThread(QThread):
    """后台处理线程"""

    progress = Signal(object)  # ProgressInfo
    finished = Signal(str)     # 输出路径
    error = Signal(str)        # 错误信息

    def __init__(self, config: Config):
        super().__init__()
        self.config = config
        self.workflow = None

    def run(self):
        try:
            self.workflow = Workflow(self.config)
            output_path = self.workflow.run(progress_callback=self._on_progress)
            self.finished.emit(str(output_path))
        except Exception as e:
            self.error.emit(str(e))

    def _on_progress(self, info: ProgressInfo):
        self.progress.emit(info)

    def stop(self):
        if self.workflow:
            self.workflow.stop()


class MainWindow(QMainWindow):
    """主窗口"""

    def __init__(self):
        super().__init__()

        self.config = Config()
        self.worker: WorkerThread | None = None

        self._init_ui()
        self._load_default_config()

    @staticmethod
    def _make_info_button(tooltip: str) -> QPushButton:
        """创建带提示信息的 (?) 按钮"""
        btn = QPushButton("?")
        btn.setFixedSize(20, 20)
        btn.setToolTip(tooltip)
        btn.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        btn.setStyleSheet(
            "QPushButton { border: 1px solid #999; border-radius: 10px; "
            "background: #eee; color: #555; font-size: 11px; font-weight: bold; }"
            "QPushButton:hover { background: #ddd; }"
        )
        return btn

    def _init_ui(self):
        """初始化界面"""
        self.setWindowTitle("DailySelfie - 成长视频制作工具")
        self.setMinimumSize(600, 500)

        # 中心部件
        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)

        # ── 输入目录 ──
        input_group = QGroupBox("输入设置")
        input_layout = QVBoxLayout(input_group)

        dir_layout = QHBoxLayout()
        self.dir_label = QLabel("未选择目录")
        self.dir_label.setWordWrap(True)
        dir_layout.addWidget(self.dir_label, stretch=1)
        dir_layout.addWidget(self._make_info_button("包含照片的文件夹路径，支持子目录递归扫描"))

        self.btn_select_dir = QPushButton("选择目录")
        self.btn_select_dir.clicked.connect(self._select_directory)
        dir_layout.addWidget(self.btn_select_dir)

        input_layout.addLayout(dir_layout)
        layout.addWidget(input_group)

        # ── 输出设置 ──
        output_group = QGroupBox("输出设置")
        output_layout = QVBoxLayout(output_group)

        # 分辨率
        res_layout = QHBoxLayout()
        res_layout.addWidget(QLabel("分辨率:"))
        self.spin_width = QSpinBox()
        self.spin_width.setRange(128, 1920)
        self.spin_width.setValue(1080)
        self.spin_width.setSingleStep(64)
        res_layout.addWidget(self.spin_width)
        res_layout.addWidget(QLabel("×"))
        self.spin_height = QSpinBox()
        self.spin_height.setRange(128, 1920)
        self.spin_height.setValue(1080)
        self.spin_height.setSingleStep(64)
        res_layout.addWidget(self.spin_height)
        res_layout.addWidget(self._make_info_button("输出视频的分辨率（宽×高），非正方形照片会以黑边填充"))
        output_layout.addLayout(res_layout)

        # FPS
        fps_layout = QHBoxLayout()
        fps_layout.addWidget(QLabel("帧率:"))
        self.spin_fps = QSpinBox()
        self.spin_fps.setRange(1, 60)
        self.spin_fps.setValue(30)
        fps_layout.addWidget(self.spin_fps)
        fps_layout.addWidget(QLabel("fps"))
        fps_layout.addWidget(self._make_info_button("视频播放速度，30fps 约为每张照片 0.033 秒"))
        fps_layout.addStretch()
        output_layout.addLayout(fps_layout)

        # 编码器
        codec_layout = QHBoxLayout()
        codec_layout.addWidget(QLabel("编码器:"))
        self.combo_codec = QComboBox()
        self.combo_codec.addItems(["mp4v", "avc1", "H264"])
        codec_layout.addWidget(self.combo_codec)
        codec_layout.addWidget(self._make_info_button("mp4v 兼容性最好；avc1/H264 体积更小但需解码支持"))
        codec_layout.addStretch()
        output_layout.addLayout(codec_layout)

        layout.addWidget(output_group)

        # ── 检测设置 ──
        detect_group = QGroupBox("检测设置")
        detect_layout = QVBoxLayout(detect_group)

        # 置信度
        conf_layout = QHBoxLayout()
        conf_layout.addWidget(QLabel("最小置信度:"))
        self.spin_confidence = QDoubleSpinBox()
        self.spin_confidence.setRange(0.1, 1.0)
        self.spin_confidence.setValue(0.5)
        self.spin_confidence.setSingleStep(0.05)
        conf_layout.addWidget(self.spin_confidence)
        conf_layout.addWidget(self._make_info_button("过滤低质量检测，值越高越严格，0.5 适合大多数照片"))
        conf_layout.addStretch()
        detect_layout.addLayout(conf_layout)

        # 跳过失败
        skip_layout = QHBoxLayout()
        self.check_skip_failed = QCheckBox("跳过检测失败的帧")
        self.check_skip_failed.setChecked(True)
        skip_layout.addWidget(self.check_skip_failed)
        skip_layout.addWidget(self._make_info_button("未检测到人脸的照片将被跳过，不会出现在视频中"))
        skip_layout.addStretch()
        detect_layout.addLayout(skip_layout)

        layout.addWidget(detect_group)

        # ── 进度显示 ──
        progress_group = QGroupBox("处理进度")
        progress_layout = QVBoxLayout(progress_group)

        self.label_stage = QLabel("就绪")
        progress_layout.addWidget(self.label_stage)

        self.label_progress = QLabel("")
        progress_layout.addWidget(self.label_progress)

        from PySide6.QtWidgets import QProgressBar
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        progress_layout.addWidget(self.progress_bar)

        layout.addWidget(progress_group)

        # ── 控制按钮 ──
        btn_layout = QHBoxLayout()

        self.btn_start = QPushButton("开始处理")
        self.btn_start.clicked.connect(self._start_processing)
        self.btn_start.setMinimumHeight(40)
        btn_layout.addWidget(self.btn_start)

        self.btn_stop = QPushButton("停止")
        self.btn_stop.clicked.connect(self._stop_processing)
        self.btn_stop.setEnabled(False)
        self.btn_stop.setMinimumHeight(40)
        btn_layout.addWidget(self.btn_stop)

        layout.addLayout(btn_layout)

    def _load_default_config(self):
        """加载默认配置"""
        self.spin_width.setValue(self.config.output_width)
        self.spin_height.setValue(self.config.output_height)
        self.spin_fps.setValue(self.config.fps)
        self.spin_confidence.setValue(self.config.min_confidence)
        self.check_skip_failed.setChecked(self.config.skip_failed)

    def _select_directory(self):
        """选择输入目录"""
        dir_path = QFileDialog.getExistingDirectory(self, "选择照片目录")
        if dir_path:
            self.config.input_dir = Path(dir_path)
            self.dir_label.setText(str(dir_path))

    def _update_config(self):
        """从界面更新配置"""
        self.config.output_width = self.spin_width.value()
        self.config.output_height = self.spin_height.value()
        self.config.fps = self.spin_fps.value()
        self.config.codec = self.combo_codec.currentText()
        self.config.min_confidence = self.spin_confidence.value()
        self.config.skip_failed = self.check_skip_failed.isChecked()

    def _start_processing(self):
        """开始处理"""
        if not self.config.input_dir:
            self.label_stage.setText("请先选择照片目录")
            return

        self._update_config()

        # 设置输出路径
        self.config.output_path = self.config.input_dir / "output.mp4"

        # 禁用界面
        self.btn_start.setEnabled(False)
        self.btn_stop.setEnabled(True)
        self.btn_select_dir.setEnabled(False)

        # 启动后台线程
        self.worker = WorkerThread(self.config)
        self.worker.progress.connect(self._on_progress)
        self.worker.finished.connect(self._on_finished)
        self.worker.error.connect(self._on_error)
        self.worker.start()

    def _stop_processing(self):
        """停止处理"""
        if self.worker:
            self.worker.stop()

    def _on_progress(self, info: ProgressInfo):
        """更新进度"""
        stage_names = {
            WorkflowStage.SCANNING: "扫描图片",
            WorkflowStage.PARSING_EXIF: "解析时间",
            WorkflowStage.DETECTING_FACES: "检测人脸",
            WorkflowStage.COMPUTING_REFERENCE: "计算参考",
            WorkflowStage.ALIGNING: "对齐图像",
            WorkflowStage.ENCODING: "编码视频",
            WorkflowStage.COMPLETED: "完成",
            WorkflowStage.ERROR: "错误",
        }

        stage_name = stage_names.get(info.stage, str(info.stage))
        self.label_stage.setText(f"[{stage_name}] {info.message}")

        if info.total > 0:
            self.progress_bar.setValue(int(info.percent))
            self.label_progress.setText(f"{info.current} / {info.total}")

    def _on_finished(self, output_path: str):
        """处理完成"""
        self.label_stage.setText(f"✓ 视频已生成: {output_path}")
        self.progress_bar.setValue(100)
        self._reset_ui()

    def _on_error(self, error_msg: str):
        """处理出错"""
        self.label_stage.setText(f"✗ 错误: {error_msg}")
        self._reset_ui()

    def _reset_ui(self):
        """重置界面状态"""
        self.btn_start.setEnabled(True)
        self.btn_stop.setEnabled(False)
        self.btn_select_dir.setEnabled(True)
        self.worker = None
