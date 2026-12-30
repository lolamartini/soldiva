@echo off
title Solderbird
cd /d "%~dp0"
set PY=python
python -c "import sys" >nul 2>nul || set PY=py -3
%PY% -c "import sys; sys.exit(sys.version_info < (3, 8))" >nul 2>nul
if errorlevel 1 (
  echo Solderbird needs Python 3.8 or newer. Get it from https://www.python.org/downloads/
  echo and tick "Add python.exe to PATH" while installing. Then start this again.
  pause
  exit /b 1
)
%PY% server.py --open
if errorlevel 1 pause
