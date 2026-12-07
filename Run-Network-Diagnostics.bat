@echo off
setlocal
cd /d "%~dp0"
title Network-Diagnostics

echo ================================================================================
echo  Network-Diagnostics

echo  V0IDNETWORK - Advanced Developer Network and Toolchain Diagnostics
echo ================================================================================

where py >nul 2>nul
if errorlevel 1 goto use_python
py -3.10 --version >nul 2>nul
if errorlevel 1 (
    set "PYTHON=py -3"
) else (
    set "PYTHON=py -3.10"
)
goto python_selected

:use_python
where python >nul 2>nul
if errorlevel 1 (
    echo Python 3.10 or newer was not found.
    echo Install Python from https://www.python.org/downloads/ and enable PATH integration.
    pause
    exit /b 1
)
set "PYTHON=python"

:python_selected
%PYTHON% -c "import sys; raise SystemExit(0 if sys.version_info >= (3,10) else 1)"
if errorlevel 1 (
    echo Network-Diagnostics requires Python 3.10 or newer.
    pause
    exit /b 1
)

if exist ".venv\Scripts\python.exe" (
    .venv\Scripts\python.exe -c "import sys; raise SystemExit(0 if sys.version_info >= (3,10) else 1)"
    if errorlevel 1 (
        echo Existing virtual environment uses an older Python. Recreating it...
        rmdir /s /q ".venv"
        if exist ".venv" goto error
    )
)

if not exist ".venv\Scripts\python.exe" (
    echo Creating local virtual environment...
    %PYTHON% -m venv .venv
    if errorlevel 1 goto error
)

.venv\Scripts\python.exe network_diagnostics.py %*
set "EXITCODE=%errorlevel%"
echo.
if not "%EXITCODE%"=="0" echo Network-Diagnostics exited with code %EXITCODE%.
pause
exit /b %EXITCODE%

:error
echo Network-Diagnostics could not prepare its Python environment.
pause
exit /b 1
