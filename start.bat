@echo off
chcp 65001 >nul
cd /d "%~dp0"
title 面试复仇者

if not exist .venv (
  echo [1/3] 首次运行：创建 Python 虚拟环境...
  python -m venv .venv
)

echo [2/3] 检查依赖...
call .venv\Scripts\activate.bat
pip install -q -r backend\requirements.txt || pip install -q -r backend\requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple

echo [3/3] 启动服务...
echo.
echo   本机访问:  http://localhost:8000
echo   手机访问:  同一 WiFi 下访问 http://本机IP:8000，本机 IP 如下:
ipconfig | findstr /i "IPv4"
echo.
start /b cmd /c "timeout /t 3 >nul & start http://localhost:8000"
python -m uvicorn backend.app.main:app --host 0.0.0.0 --port 8000
pause
