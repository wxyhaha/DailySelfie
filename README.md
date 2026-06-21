# DailySelfie

自动制作「成长时间轴视频」的桌面工具。

## 功能

- 批量导入照片目录（支持递归子目录）
- 自动按拍摄时间排序
- InsightFace 人脸检测（5 关键点）
- 基于关键点的图像对齐，保留原始背景
- 生成 MP4 视频（默认 1080×1080）

## 安装

```bash
# 创建虚拟环境
python -m venv .venv
.venv\Scripts\activate

# 安装依赖
pip install -r requirements.txt
```

## 运行

```bash
python main.py
```

## 打包

```bash
# 安装依赖
pip install pyinstaller

# 打包
pyinstaller --noconsole --onefile --name DailySelfie --hidden-import insightface --hidden-import onnxruntime --hidden-import cv2 --hidden-import numpy --hidden-import PySide6 main.py

# 复制 InsightFace 模型
mkdir -p dist/.insightface/models
cp -r ~/.insightface/models/* dist/.insightface/models/
```

## 技术栈

- **GUI**: PySide6
- **人脸检测**: InsightFace (5 关键点)
- **图像处理**: OpenCV
- **打包**: PyInstaller / Nuitka

## 目录结构

```
├── main.py              # 程序入口
├── ui/                  # GUI 模块
│   └── main_window.py   # 主窗口
├── core/                # 业务逻辑
│   ├── config.py        # 配置管理
│   └── workflow.py      # 工作流调度
├── engine/              # 处理引擎
│   ├── exif_parser.py   # EXIF 解析
│   ├── face_detector.py # 人脸检测
│   ├── image_aligner.py # 图像对齐
│   └── video_encoder.py # 视频编码
└── utils/               # 工具函数
    ├── logger.py        # 日志配置
    └── file_utils.py    # 文件操作
```

## MVP 功能

- [x] 目录导入 + 递归扫描子目录
- [x] EXIF 时间解析 + 排序
- [x] InsightFace 人脸检测（5 关键点）
- [x] 基于关键点的图像对齐，保留原始背景
- [x] MP4 视频输出（1080×1080）
- [x] PySide6 进度界面

