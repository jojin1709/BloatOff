@echo off
REM Build BloatOff.exe (one-dir) + copy adb next to it.
set "PY=py"
where py >nul 2>nul || set "PY=%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
echo Using: %PY%
echo Installing build tools...
"%PY%" -m pip install pyinstaller PySide6
echo Building...
"%PY%" -m PyInstaller --noconfirm --windowed --onedir --name BloatOff --icon assets\bloat-off.ico --add-data "bloatdb;bloatdb" --add-data "assets;assets" main.py
if not exist platform-tools\adb.exe (
  echo adb missing - downloading Google platform-tools...
  "%PY%" download_adb.py
)
echo Copying platform-tools...
if exist platform-tools\adb.exe (
  if not exist dist\BloatOff\platform-tools mkdir dist\BloatOff\platform-tools
  copy /Y platform-tools\adb.exe dist\BloatOff\platform-tools\
  copy /Y platform-tools\AdbWinApi.dll dist\BloatOff\platform-tools\ 2>nul
  copy /Y platform-tools\AdbWinUsbApi.dll dist\BloatOff\platform-tools\ 2>nul
) else (
  echo WARNING: platform-tools missing. Run: %PY% download_adb.py  then rebuild.
)
echo Done: dist\BloatOff\BloatOff.exe
pause
