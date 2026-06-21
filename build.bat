@echo off
chcp 65001 >nul
echo ========================================
echo   snap-calc 打包脚本
echo ========================================
echo.

REM 检查 PyInstaller 是否已安装
pip show pyinstaller >nul 2>&1
if %errorlevel% neq 0 (
    echo [信息] PyInstaller 未安装，正在安装...
    pip install pyinstaller
    if %errorlevel% neq 0 (
        echo [错误] PyInstaller 安装失败，请检查 pip 配置后重试。
        pause
        exit /b 1
    )
)

echo [1/2] 清理旧的构建文件...
if exist build rmdir /s /q build
if exist dist rmdir /s /q dist

echo [2/2] 开始打包...
pyinstaller --onefile --windowed --name snap-calc main.py

if %errorlevel% equ 0 (
    echo.
    echo ========================================
    echo   打包成功！
    echo   输出文件: dist\snap-calc.exe
    echo ========================================
) else (
    echo.
    echo [错误] 打包失败，请检查上方输出信息。
)

pause
