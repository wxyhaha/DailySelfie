# DailySelfie

自动制作「成长时间轴视频」的桌面工具。

## 功能

- 批量导入照片目录
- 自动按拍摄时间排序
- InsightFace 人脸检测（106 关键点）
- 基于关键点的图像对齐
- 统一裁剪输出
- 生成 MP4 视频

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
# 安装 PyInstaller
pip install pyinstaller

# 打包
pyinstaller dailyselfie.spec
```

## 技术栈

- **GUI**: PySide6
- **人脸检测**: InsightFace (106 关键点)
- **图像处理**: OpenCV
- **打包**: PyInstaller / Nuitka

## 目录结构

```
dailyselfie/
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
│   ├── image_cropper.py # 图像裁剪
│   └── video_encoder.py # 视频编码
└── utils/               # 工具函数
    ├── logger.py        # 日志配置
    └── file_utils.py    # 文件操作
```

## MVP 功能

- [x] 目录导入 + 文件扫描
- [x] EXIF 时间解析 + 排序
- [x] InsightFace 人脸检测
- [x] 基于关键点的图像对齐
- [x] 固定尺寸面部裁剪
- [x] MP4 视频输出
- [x] PySide6 进度界面

## 后续计划

- 预览功能（前后对比）
- 多人脸检测 + 选择
- 背景虚化/替换
- 过渡动画（淡入淡出）
- 音频叠加
- HEIC 格式支持
