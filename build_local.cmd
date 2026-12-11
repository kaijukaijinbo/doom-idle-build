@echo off
REM build_local.cmd -- build bin\DOOM_IDLE.exe on THIS machine directly,
REM with no GitHub account, token, push, or network round-trip involved at
REM all. Use this for fast iteration while developing (seconds, not minutes,
REM and every error prints straight to this window instead of being buried
REM in a remote Actions log). Keep using run_setup.cmd / setup_and_build.pyw
REM for an official release build: it builds on a clean GitHub-hosted
REM Windows runner rather than whatever happens to be installed here, which
REM matters once this needs to be reproducible for someone else's machine.
REM PyInstaller itself needs no C/C++ toolchain -- it ships prebuilt
REM bootloaders -- so this works with just python.org Python installed.
setlocal
cd /d "%~dp0"

where py >nul 2>nul
if %ERRORLEVEL%==0 (
    set "PYEXE=py"
) else (
    where python >nul 2>nul
    if %ERRORLEVEL%==0 (
        set "PYEXE=python"
    ) else (
        echo Could not find a Python interpreter on PATH ^(tried py, python^).
        echo Install Python from python.org and make sure "Add python.exe to PATH"
        echo is checked during setup, then run this file again.
        pause
        exit /b 1
    )
)

echo Using interpreter: %PYEXE%
echo.
echo Installing/upgrading build dependencies (Pillow, numpy, pyinstaller)...
%PYEXE% -m pip install --upgrade -r requirements.txt pyinstaller
if errorlevel 1 (
    echo.
    echo pip install failed -- see the output above.
    pause
    exit /b 1
)

echo.
echo Building with PyInstaller (one-file mode -- see build.spec)...
%PYEXE% -m PyInstaller build.spec --noconfirm --clean
if errorlevel 1 (
    echo.
    echo PyInstaller build failed -- see the output above.
    pause
    exit /b 1
)

if not exist "dist\DOOM_IDLE.exe" (
    echo.
    echo Build reported success but dist\DOOM_IDLE.exe is missing -- something's wrong.
    pause
    exit /b 1
)

if not exist "bin" mkdir "bin"
copy /Y "dist\DOOM_IDLE.exe" "bin\DOOM_IDLE.exe" >nul

echo.
echo Done. bin\DOOM_IDLE.exe is in place -- double-click Launch.vbs.
pause
