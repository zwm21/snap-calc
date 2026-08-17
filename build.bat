@echo off
chcp 65001 >nul
echo ========================================
echo   snap-calc 打包脚本
echo ========================================
echo.

REM 某些打包工具残留的 TCL_LIBRARY/TK_LIBRARY 环境变量会指向已删除的
REM PyInstaller 临时目录，误导 tkinter 与 PyInstaller hook，这里强制清空
set "TCL_LIBRARY="
set "TK_LIBRARY="

REM 检查 PyInstaller 是否已安装（版本与 pyproject.toml 的 build 依赖一致）
python -m pip show pyinstaller >nul 2>&1
if %errorlevel% neq 0 (
    echo [信息] PyInstaller 未安装，正在安装固定版本...
    python -m pip install "pyinstaller==6.11.1"
    if %errorlevel% neq 0 (
        echo [错误] PyInstaller 安装失败，请检查 pip 配置后重试。
        pause
        exit /b 1
    )
)

echo [1/2] 运行测试...
python -m pytest -q
if %errorlevel% neq 0 (
    echo [错误] 测试未通过，已中止打包。
    pause
    exit /b 1
)

echo [2/2] 开始打包...
python -m PyInstaller --onefile --windowed --name snap-calc --clean --noconfirm main.py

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
