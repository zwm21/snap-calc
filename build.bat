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

REM 检查 PyInstaller 版本是否与 pyproject.toml 的 build 依赖一致
python -c "import importlib.metadata as m; raise SystemExit(0 if m.version('pyinstaller') == '6.21.0' else 1)" >nul 2>&1
if %errorlevel% neq 0 (
    echo [信息] PyInstaller 版本不符，正在安装固定版本...
    python -m pip install --upgrade "pyinstaller==6.21.0"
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

echo [2/2] 开始打包（onedir，便于审查 Qt 插件与 LGPL 运行库）...
python -m PyInstaller --onedir --windowed --name snap-calc --icon=assets\snap-calc.ico --add-data "assets\snap-calc.ico;assets" --clean --noconfirm main.py

if %errorlevel% equ 0 (
    echo.
    echo ========================================
    echo   打包成功！
    echo   输出目录: dist\snap-calc\
    echo   启动文件: dist\snap-calc\snap-calc.exe
    echo ========================================
) else (
    echo.
    echo [错误] 打包失败，请检查上方输出信息。
)
pause
