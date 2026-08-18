@echo off
setlocal

python -m pytest -q
if errorlevel 1 exit /b %errorlevel%

if not exist "HYWenHei-65W.ttf" exit /b 1

python -m PyInstaller ^
    --onedir ^
    --windowed ^
    --name snap-calc ^
    --icon assets\snap-calc.ico ^
    --add-data "assets\snap-calc.ico;assets" ^
    --add-data "HYWenHei-65W.ttf;." ^
    --clean ^
    --noconfirm ^
    main.py

exit /b %errorlevel%
