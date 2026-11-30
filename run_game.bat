@echo off
chcp 65001 > nul
cd /d "%~dp0"
rem ------------------------------------------------------------
rem  파이썬 찾기 (노트북·데스크탑 둘 다 되게, 위에서부터 먼저 찾은 것 사용)
rem   노트북 : anaconda3 → miniforge3
rem   데스크탑: venvs\gameprog(수업용 가상환경) → 설치된 Python 3.x
rem   그 외   : py 런처 → PATH의 python
rem ------------------------------------------------------------
set PY=
if exist "%USERPROFILE%\anaconda3\python.exe" set "PY=%USERPROFILE%\anaconda3\python.exe"
if not defined PY if exist "%USERPROFILE%\miniforge3\python.exe" set "PY=%USERPROFILE%\miniforge3\python.exe"
if not defined PY if exist "%USERPROFILE%\venvs\gameprog\Scripts\python.exe" set "PY=%USERPROFILE%\venvs\gameprog\Scripts\python.exe"
if not defined PY for /d %%D in ("%LOCALAPPDATA%\Programs\Python\Python3*") do if exist "%%D\python.exe" set "PY=%%D\python.exe"
if not defined PY (
  py -3 --version >nul 2>nul && set "PY=py -3"
)
if not defined PY set "PY=python"

echo 사용하는 파이썬: %PY%
%PY% --version
if errorlevel 1 (
  echo.
  echo 파이썬을 찾지 못했습니다. https://www.python.org 에서 설치한 뒤 다시 실행하세요.
  pause
  exit /b 1
)

%PY% -c "import pygame" 2>nul || (
  echo pygame이 없어 설치합니다...
  %PY% -m pip install pygame
)
%PY% main.py
if errorlevel 1 pause
