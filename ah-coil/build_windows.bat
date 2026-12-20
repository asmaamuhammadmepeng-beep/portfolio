@echo off
REM Builds dist\installer\AH-Coil-Setup-1.0.0.exe
REM Needs: Python 3.10+ (python.org) and Inno Setup 6 (https://jrsoftware.org/isinfo.php)
setlocal
cd /d "%~dp0"
python -m venv .venv || goto :err
call .venv\Scripts\activate.bat
python -m pip install --upgrade pip
pip install -r requirements.txt pyinstaller || goto :err
python tools\make_icons.py || goto :err
pyinstaller --noconfirm --clean installer\ah_coil.spec || goto :err
set ISCC="%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
if not exist %ISCC% set ISCC="%ProgramFiles%\Inno Setup 6\ISCC.exe"
if not exist %ISCC% (
  echo Inno Setup 6 not found. The app is built in "dist\AH Coil\" - install Inno Setup to make the installer.
  exit /b 1
)
%ISCC% installer\ah_coil.iss || goto :err
echo.
echo Installer ready: dist\installer\AH-Coil-Setup-1.0.0.exe
exit /b 0
:err
echo Build failed.
exit /b 1
