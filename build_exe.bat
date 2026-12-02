@echo off
setlocal
cd /d "%~dp0"

set "PY=python"
where python >nul 2>nul || set "PY=py"

if not exist "icon.ico" (
  echo ERROR: icon.ico not found. Put the program icon next to by_king_tournament.py and run again.
  pause
  exit /b 1
)

if not exist "logo.png" (
  echo ERROR: logo.png not found. Put the in-app logo next to by_king_tournament.py and run again.
  pause
  exit /b 1
)

echo === 1/4  Installing dependencies ===
%PY% -m pip install --upgrade pip
if errorlevel 1 goto error
%PY% -m pip install -r requirements.txt
if errorlevel 1 goto error

echo === 2/4  Checking icon ===
%PY% prepare_icons.py
if errorlevel 1 goto error

echo === 3/4  Building exe ===
%PY% -m PyInstaller --noconfirm --clean --onefile --windowed --name "BY King Tournament" --icon "icon.ico" --add-data "logo.png;." --add-data "icon.ico;." --collect-all customtkinter by_king_tournament.py
if errorlevel 1 goto error

echo === 4/4  Installer (optional, needs Inno Setup 6) ===
set "ISCC=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
if not exist "%ISCC%" set "ISCC=%ProgramFiles%\Inno Setup 6\ISCC.exe"
if not exist "%ISCC%" goto noinno

"%ISCC%" installer.iss
if errorlevel 1 goto error
echo.
echo DONE:
echo   Portable exe: dist\BY King Tournament.exe
echo   Installer:    installer_output\BYKingTournament_Setup.exe
goto end

:noinno
echo Inno Setup not found - skipping the installer.
echo.
echo DONE: dist\BY King Tournament.exe

:end
pause
exit /b 0

:error
echo.
echo BUILD FAILED. See the messages above.
pause
exit /b 1
