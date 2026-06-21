@echo off
echo === DailySelfie Nuitka Build ===
echo.

REM Activate venv
call .venv\Scripts\activate

REM Build with Nuitka
python -m nuitka ^
    --standalone ^
    --enable-plugin=pyside6 ^
    --include-data-dir=.venv\Lib\site-packages\insightface\models=insightface/models ^
    --include-package=insightface ^
    --include-package=onnxruntime ^
    --include-package=cv2 ^
    --include-package=numpy ^
    --include-package=PySide6 ^
    --windows-console-mode=disable ^
    --output-dir=dist ^
    --output-filename=DailySelfie.exe ^
    main.py

echo.
echo === Build Complete ===
pause
