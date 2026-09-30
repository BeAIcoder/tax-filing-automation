@echo off
setlocal EnableExtensions EnableDelayedExpansion
REM ========================================
REM 税金底稿自动填报系统 - EXE打包脚本
REM ========================================

echo.
echo ========================================
echo 税金底稿自动填报系统 - EXE打包工具
echo ========================================
echo.

REM 设置变量
set APP_NAME=税金底稿自动填报
set MAIN_SCRIPT=gui\app.py
set SPEC_FILE=tax_worksheet.spec

REM 检查Python环境
echo [1/7] 检查Python环境...
python --version >nul 2>&1
if errorlevel 1 (
    echo 错误: 未找到Python，请先安装Python 3.8+
    pause
    exit /b 1
)
echo Python环境检查通过

REM 检查虚拟环境
echo [2/7] 检查虚拟环境...
if not exist "venv_build\Scripts\activate.bat" (
    goto create_venv
)

venv_build\Scripts\python.exe --version >nul 2>&1
if errorlevel 1 (
    echo 检测到失效的虚拟环境，正在重建...
    rmdir /s /q venv_build
    goto create_venv
)

echo 虚拟环境已存在
goto activate_venv

:create_venv
    echo 创建虚拟环境...
    python -m venv venv_build
    if errorlevel 1 (
        echo 错误: 创建虚拟环境失败
        pause
        exit /b 1
    )
    echo 虚拟环境创建成功

:activate_venv

REM 激活虚拟环境
echo [3/7] 激活虚拟环境...
call venv_build\Scripts\activate.bat

REM 安装依赖
echo [4/7] 安装依赖...
pip install --upgrade pip >nul 2>&1
pip install -r requirements.txt >nul 2>&1
if errorlevel 1 (
    echo 警告: 部分依赖安装失败，继续打包...
)
pip install "pyinstaller>=5.0.0" >nul 2>&1
if errorlevel 1 (
    echo 错误: PyInstaller安装失败
    pause
    exit /b 1
)
echo 依赖安装完成

REM 清理旧的构建文件
echo [5/7] 清理旧的构建文件...
if exist "build" (
    rmdir /s /q build
    echo 已删除 build 目录
)
if exist "dist" (
    rmdir /s /q dist
    echo 已删除 dist 目录
)
if exist "__pycache__" (
    rmdir /s /q __pycache__
)
for /r %%i in (*.pyc) do del /f /q "%%i"

REM 检查资源文件
echo [6/7] 检查资源文件...
if not exist "config\tax_config.json" (
    echo 错误: 配置文件不存在 config\tax_config.json
    pause
    exit /b 1
)
if not exist "templates" (
    echo 警告: templates 目录不存在
)

REM 生成spec文件（如果不存在）
if not exist "%SPEC_FILE%" (
    echo [6/7] 生成PyInstaller配置文件...
    pyi-makespec --onefile --windowed --name "%APP_NAME%" %MAIN_SCRIPT%
    echo.
    echo ========================================
    echo 配置文件已生成: %SPEC_FILE%
    echo ========================================
    echo.
    echo 重要提示:
    echo 1. 请编辑 %SPEC_FILE% 文件
    echo 2. 添加资源文件配置:
    echo    datas = [
    echo        ('config/tax_config.json', 'config'),
    echo        ('templates', 'templates'),
    echo    ]
    echo 3. 添加隐式导入:
    echo    hiddenimports = [
    echo        'openpyxl', 'decimal', 'json', ...
    echo    ]
    echo 4. 保存后重新运行此脚本
    echo.
    pause
    exit /b 0
)

REM 开始打包
echo [7/7] 开始打包...
echo.
pyinstaller --clean --noconfirm %SPEC_FILE%

if errorlevel 1 (
    echo.
    echo ========================================
    echo 打包失败！请检查错误信息。
    echo ========================================
    pause
    exit /b 1
)

REM 验证打包结果
echo.
echo 验证打包结果...
if exist "dist\%APP_NAME%.exe" (
    echo.
    echo ========================================
    echo 打包成功！
    echo ========================================
    echo.
    
    REM 获取文件大小
    for %%F in ("dist\%APP_NAME%.exe") do (
        set /a sizeMB=%%~zF / 1048576
    )
    
    echo 输出文件: dist\%APP_NAME%.exe
    echo 文件大小: !sizeMB! MB
    echo.
    echo 下一步:
    echo 1. 测试运行 dist\%APP_NAME%.exe
    echo 2. 检查所有功能是否正常
    echo 3. 准备分发包
    echo.
    echo ========================================
) else (
    echo 错误: 未找到生成的EXE文件
    pause
    exit /b 1
)

pause
