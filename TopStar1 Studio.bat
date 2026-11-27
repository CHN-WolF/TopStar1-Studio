@echo off
setlocal EnableExtensions
call :findpy
if not defined PY goto installpy

set "SCRIPT="
for /d %%D in ("%~dp0*") do if exist "%%~D\topstar_tool.py" set "SCRIPT=%%~D\topstar_tool.py"
if not defined SCRIPT (
  echo Pack script not found next to this bat.
  pause
  exit /b 1
)

set "STAMP_DIR=%LOCALAPPDATA%\TopStar1Studio"
set "STAMP_FILE=%STAMP_DIR%\deps_ok.txt"
set "STAMP_PY="
if exist "%STAMP_FILE%" for /f "usebackq delims=" %%L in ("%STAMP_FILE%") do if not defined STAMP_PY set "STAMP_PY=%%L"

if not "%~1"=="" goto checkdeps
if /i not "%STAMP_PY%"=="%PY%" goto checkdeps
if not defined PYW goto checkdeps
start "" "%PYW%" "%SCRIPT%"
exit /b 0

:installpy
echo Python not found. Installing Python. This can take a minute.
set "INSTALLER="
for /d %%D in ("%~dp0*") do if exist "%%~D\python-3.15.2-amd64.exe" set "INSTALLER=%%~D\python-3.15.2-amd64.exe"
if not defined INSTALLER for /d %%D in ("%~dp0*") do if exist "%%~D\python-3.14.10-amd64.exe" set "INSTALLER=%%~D\python-3.14.10-amd64.exe"
if not defined INSTALLER (
  echo Python installer not found next to this bat.
  pause
  exit /b 1
)
start /wait "" "%INSTALLER%" /passive InstallAllUsers=0 PrependPath=1 Include_test=0 Include_pip=1
if errorlevel 3010 goto installed
if errorlevel 1 (
  echo Python install failed.
  pause
  exit /b 1
)
:installed
call :findpy
if defined PY goto findscript
echo Python install finished, but python.exe was not found.
pause
exit /b 1

:findscript
set "SCRIPT="
for /d %%D in ("%~dp0*") do if exist "%%~D\topstar_tool.py" set "SCRIPT=%%~D\topstar_tool.py"
if not defined SCRIPT (
  echo Pack script not found next to this bat.
  pause
  exit /b 1
)
set "STAMP_DIR=%LOCALAPPDATA%\TopStar1Studio"
set "STAMP_FILE=%STAMP_DIR%\deps_ok.txt"

:checkdeps
"%PY%" -c "import Crypto, PIL, numpy, webview" 1>nul 2>nul
if not errorlevel 1 goto depsok

"%PY%" -c "import Crypto" 1>nul 2>nul
if errorlevel 1 (
  echo Installing pycryptodome ...
  "%PY%" -m pip install --no-index --find-links="%~dp0³ÌÐò" pycryptodome >nul 2>nul
  if errorlevel 1 "%PY%" -m pip install pycryptodome
  if errorlevel 1 (
    echo pip install failed. Check network and retry.
    pause
    exit /b 1
  )
)
"%PY%" -c "from PIL import Image; import numpy" 1>nul 2>nul
if errorlevel 1 (
  echo Installing pillow numpy ...
  "%PY%" -m pip install pillow numpy
  if errorlevel 1 (
    echo pip install failed. Check network and retry.
    pause
    exit /b 1
  )
)
"%PY%" -c "import webview" 1>nul 2>nul
if errorlevel 1 (
  echo Installing pywebview ...
  "%PY%" -m pip install pywebview
  if errorlevel 1 (
    echo pip install pywebview failed. Check network and retry.
    pause
    exit /b 1
  )
)

:depsok
if not exist "%STAMP_DIR%" mkdir "%STAMP_DIR%" 2>nul
>"%STAMP_FILE%" echo(%PY%

if not "%~1"=="" goto withargs
if defined PYW (
  start "" "%PYW%" "%SCRIPT%"
  exit /b 0
)
start "" "%PY%" "%SCRIPT%"
exit /b 0

:withargs
set "IS_T2_GUI="
if exist "%~1\preview_*.pak" set "IS_T2_GUI=1"
if not defined IS_T2_GUI for /d %%S in ("%~1\*") do if exist "%%~S\preview_*.pak" set "IS_T2_GUI=1"
if not defined IS_T2_GUI goto runcli
if not defined PYW goto runcli
start "" "%PYW%" "%SCRIPT%" %*
exit /b 0

:runcli
"%PY%" "%SCRIPT%" %*
set "ERR=%ERRORLEVEL%"
echo.
pause
exit /b %ERR%

:findpy
set "PY="
set "PYW="
if exist "%LOCALAPPDATA%\Python\bin\python.exe" set "PY=%LOCALAPPDATA%\Python\bin\python.exe"
if not defined PY if exist "%LOCALAPPDATA%\Python\pythoncore-3.15-64\python.exe" set "PY=%LOCALAPPDATA%\Python\pythoncore-3.15-64\python.exe"
if not defined PY if exist "%LOCALAPPDATA%\Programs\Python\Python315\python.exe" set "PY=%LOCALAPPDATA%\Programs\Python\Python315\python.exe"
if not defined PY if exist "%LOCALAPPDATA%\Programs\Python\Python314\python.exe" set "PY=%LOCALAPPDATA%\Programs\Python\Python314\python.exe"
if not defined PY if exist "%ProgramFiles%\Python315\python.exe" set "PY=%ProgramFiles%\Python315\python.exe"
if not defined PY if exist "%ProgramFiles%\Python314\python.exe" set "PY=%ProgramFiles%\Python314\python.exe"
if defined PY goto findpyw
py -3 -c "import sys; print(sys.executable)" 1>nul 2>nul
if errorlevel 1 exit /b 0
for /f "delims=" %%P in ('py -3 -c "import sys; print(sys.executable)" 2^>nul') do set "PY=%%P"

:findpyw
if not defined PY exit /b 0
for %%I in ("%PY%") do if exist "%%~dpIpythonw.exe" set "PYW=%%~dpIpythonw.exe"
exit /b 0
