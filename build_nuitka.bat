@echo off
echo === DailySelfie Nuitka Build ===
echo.

REM Activate venv
call .venv\Scripts\activate

REM Build with Nuitka
python -m nuitka ^
    --standalone ^
    --enable-plugin=pyside6 ^
    --include-package=insightface ^
    --include-package=onnxruntime ^
    --include-package=cv2 ^
    --include-package=numpy ^
    --include-package=PySide6 ^
    --windows-console-mode=disable ^
    --output-dir=dist ^
    --output-filename=DailySelfie.exe ^
    main.py

REM Copy insightface models
echo Copying insightface models...
if not exist "dist\DailySelfie.dist" mkdir "dist\DailySelfie.dist"
xcopy /E /I /Y "%USERPROFILE%\.insightface\models" "dist\DailySelfie.dist\.insightface\models"

echo.
echo === Build Complete ===
pause
