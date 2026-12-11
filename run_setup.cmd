@echo off
REM run_setup.cmd -- use this if double-clicking setup_and_build.pyw directly
REM does nothing (a broken/missing .pyw file association is the most common
REM cause of "runs from my IDE but not from Explorer"). This bypasses that
REM association entirely by finding and invoking an interpreter directly.
setlocal
cd /d "%~dp0"

where pyw >nul 2>nul
if %ERRORLEVEL%==0 (
    start "" pyw setup_and_build.pyw
    goto :done
)
where pythonw >nul 2>nul
if %ERRORLEVEL%==0 (
    start "" pythonw setup_and_build.pyw
    goto :done
)
where py >nul 2>nul
if %ERRORLEVEL%==0 (
    start "" py setup_and_build.pyw
    goto :done
)
where python >nul 2>nul
if %ERRORLEVEL%==0 (
    start "" python setup_and_build.pyw
    goto :done
)

echo Could not find a Python interpreter on PATH ^(tried pyw, pythonw, py, python^).
echo Install Python from python.org and make sure "Add python.exe to PATH" is checked
echo during setup, then try this file again.
pause
:done
