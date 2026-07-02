#!/usr/bin/env python
"""DailySelfie 打包脚本
运行: python build.py
"""
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).parent
DIST = ROOT / "dist"
OUTPUT_NAME = "DailySelfie"

# InsightFace 需要单独添加的 data 文件
INSIGHTFACE_DATA = [
    (
        ".venv/Lib/site-packages/insightface/data/objects/meanshape_68.pkl",
        "objects",
    ),
]

PYINSTALLER_OPTS = [
    sys.executable, "-m", "PyInstaller",
    "--noconsole",
    "--onedir",
    f"--name={OUTPUT_NAME}",
    "--collect-all=insightface",
    "--collect-all=onnxruntime",
    "--collect-all=scipy",
    "--collect-all=scikit-image",
    # 精简 PySide6，去掉不用的模块
    "--exclude-module=PySide6.QtPdf",
    "--exclude-module=PySide6.QtWebEngine",
    "--exclude-module=PySide6.QtWebEngineCore",
    "--exclude-module=PySide6.QtWebEngineWidgets",
    "--exclude-module=PySide6.QtWebChannel",
    "--hidden-import=cv2",
    "--hidden-import=PySide6.QtCore",
    "--hidden-import=PySide6.QtGui",
    "--hidden-import=PySide6.QtWidgets",
    "main.py",
]

for src, dest in INSIGHTFACE_DATA:
    src_path = ROOT / src
    if src_path.exists():
        PYINSTALLER_OPTS.extend(["--add-data", f"{src_path};{dest}"])


def main():
    print("=== DailySelfie Build ===")

    # 1. Clean dist
    if DIST.exists():
        shutil.rmtree(DIST)
    print("[1/4] 清理完成")

    # 2. Run PyInstaller
    print("[2/4] 正在打包...")
    result = subprocess.run(PYINSTALLER_OPTS, cwd=ROOT)
    if result.returncode != 0:
        print("打包失败！")
        sys.exit(1)
    print("[2/4] 打包完成")

    # 3. Copy InsightFace models
    print("[3/4] 复制 InsightFace 模型...")
    models_src = Path.home() / ".insightface" / "models"
    models_dst = DIST / OUTPUT_NAME / ".insightface" / "models"
    if models_src.exists():
        models_dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(models_src, models_dst, dirs_exist_ok=True)
        print(f"  模型已复制到 {models_dst}")
    else:
        print(f"  警告: 模型目录不存在 {models_src}，请手动复制")

    # 4. Done
    print(f"[4/4] 完成！")
    print(f"  输出目录: {DIST / OUTPUT_NAME}")
    print(f"  可执行文件: {DIST / OUTPUT_NAME / f'{OUTPUT_NAME}.exe'}")


if __name__ == "__main__":
    main()
