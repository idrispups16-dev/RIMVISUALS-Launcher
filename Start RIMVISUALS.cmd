@echo off
setlocal
cd /d "%~dp0"
set "_rim_python=%LOCALAPPDATA%\Programs\Python\Python314\python.exe"
if exist "%_rim_python%" goto use_local
where py >nul 2>nul
if errorlevel 1 goto use_python
py -3.14 -c "import sys; sys.exit(0)" >nul 2>nul
if errorlevel 1 goto use_python
py -3.14 "%~dp0start_loader.py" %*
goto finish
:use_local
"%_rim_python%" "%~dp0start_loader.py" %*
goto finish
:use_python
where python >nul 2>nul
if errorlevel 1 (
  echo Не найден компонент: Python 3.14 x64. Установи его с python.org.
  pause
  exit /b 1
)
python "%~dp0start_loader.py" %*
:finish
set "_rim_code=%errorlevel%"
if not "%_rim_code%"=="0" if "%~1"=="" pause
exit /b %_rim_code%
