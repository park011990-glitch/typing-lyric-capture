@echo off
chcp 65001 > nul
cd /d "%~dp0"
echo [1/2] 필요한 라이브러리를 설치합니다. 첫 설치는 시간이 걸릴 수 있습니다.
py -m pip install --upgrade pip
py -m pip install -r requirements.txt
if errorlevel 1 (
  echo.
  echo 설치에 실패했습니다. Python 3.10~3.12 64비트가 설치되어 있는지 확인하세요.
  pause
  exit /b 1
)
echo.
echo [2/2] 프로그램을 실행합니다.
py typing_lyric_capture.py
pause
