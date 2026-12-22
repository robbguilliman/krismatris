@echo off
chcp 65001 >nul
set PYTHONUTF8=1
title Krigsspelsledaren
cd /d "%~dp0"

if not exist "backend\start.py" (
  echo Filerna saknas. Packa upp hela zip-filen först: högerklicka på den och välj Extrahera alla.
  goto stopp
)

rem agy: Zip-filen innehåller en egen inbäddad Python med alla paket klara — ingen installation krävs.
if exist "python\python.exe" (
  "python\python.exe" "backend\start.py" %*
  goto klar
)

rem Py är Pythons egen startare. Saknas den provas python.
py -3 -c "" >nul 2>nul
if not errorlevel 1 (
  py -3 "backend\start.py" %*
  goto klar
)
python -c "" >nul 2>nul
if not errorlevel 1 (
  python "backend\start.py" %*
  goto klar
)
echo Python saknas på den här datorn.
echo Hämta det på https://www.python.org/downloads/ och kryssa i "Add python.exe to PATH".
echo Dubbelklicka sedan på den här filen igen.
goto stopp

:klar
if not errorlevel 1 exit /b 0

:stopp
echo.
pause
exit /b 1
