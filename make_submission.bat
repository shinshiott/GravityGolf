@echo off
chcp 65001 > nul
cd /d "%~dp0"
rem ------------------------------------------------------------
rem  제출물 만들기 (더블클릭 한 번)
rem   1) PyInstaller로 GravityGolf.exe 만들기  (dist\GravityGolf.exe)
rem   2) 코드 + 보고서 PDF + 실행 영상 + exe + GitHub 링크를 zip 하나로
rem      → 이 폴더에 GravityGolf_2018102200.zip 이 생긴다 (e-campus에 이것을 제출)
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

echo.
echo [1/3] pygame, pyinstaller 설치 확인...
%PY% -m pip install --quiet pygame pyinstaller
if errorlevel 1 goto fail

echo.
echo [2/3] 실행 파일 만드는 중 (1~2분 걸립니다)...
if exist build rmdir /s /q build
if exist dist rmdir /s /q dist
%PY% -m PyInstaller main.py --onefile --noconsole --name GravityGolf --clean --noconfirm
if not exist dist\GravityGolf.exe goto fail

echo.
echo [3/3] zip 묶는 중...
set OUT=_zip\GravityGolf_2018102200
if exist _zip rmdir /s /q _zip
mkdir "%OUT%\Code"
xcopy /e /i /q components "%OUT%\Code\components" > nul
xcopy /e /i /q engine "%OUT%\Code\engine" > nul
xcopy /e /i /q game "%OUT%\Code\game" > nul
xcopy /e /i /q tools "%OUT%\Code\tools" > nul
xcopy /e /i /q results "%OUT%\Code\results" > nul
copy /y main.py "%OUT%\Code\" > nul
copy /y experiment.py "%OUT%\Code\" > nul
copy /y run_game.bat "%OUT%\Code\" > nul
copy /y README.md "%OUT%\Code\" > nul
for /d /r "%OUT%\Code" %%D in (__pycache__) do if exist "%%D" rmdir /s /q "%%D"
copy /y submission\GravityGolf_Report.pdf "%OUT%\" > nul
copy /y submission\GravityGolf_demo.mp4 "%OUT%\" > nul
copy /y dist\GravityGolf.exe "%OUT%\" > nul
copy /y submission\GitHub_Link.txt "%OUT%\" > nul
if exist GravityGolf_2018102200.zip del GravityGolf_2018102200.zip
powershell -NoProfile -Command "Compress-Archive -Path '_zip\GravityGolf_2018102200' -DestinationPath 'GravityGolf_2018102200.zip' -Force"
if not exist GravityGolf_2018102200.zip goto fail
rmdir /s /q _zip

echo.
echo ============================================================
echo  완료! 이 폴더의 GravityGolf_2018102200.zip 을 e-campus에 제출하세요.
echo  (먼저 dist\GravityGolf.exe 를 더블클릭해 게임이 켜지는지 확인해 보세요)
echo ============================================================
start "" "%~dp0"
pause
exit /b 0

:fail
echo.
echo 중간에 실패했습니다. 이 창의 내용을 캡처해서 Claude에게 보여 주세요.
pause
exit /b 1
