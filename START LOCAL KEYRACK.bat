
@echo off
setlocal
cd /d "%~dp0"
title LOCAL KEYRACK

echo.
echo =====================================
echo          LOCAL KEYRACK
echo =====================================
echo.

if not exist ".venv\Scripts\python.exe" (
    echo Creating Python environment...

    where py >nul 2>&1
    if errorlevel 1 goto no_python

    py -3.14 --version >nul 2>&1
    if errorlevel 1 goto no_python

    py -3.14 -m venv .venv
    if errorlevel 1 goto venv_error
)

".venv\Scripts\python.exe" -c "import customtkinter, cryptography, argon2, local_keyrack" >nul 2>&1

if errorlevel 1 (
    echo Installing LOCAL KEYRACK dependencies...
    echo This may take a few minutes on first launch.
    echo.

    ".venv\Scripts\python.exe" -m pip install -r requirements.txt
    if errorlevel 1 goto install_error

    ".venv\Scripts\python.exe" -m pip install --no-deps -e .
    if errorlevel 1 goto install_error
)

echo Starting LOCAL KEYRACK...
echo.

".venv\Scripts\python.exe" -m local_keyrack

if errorlevel 1 goto app_error

exit /b 0

:no_python
echo Python 3.14 was not found.
echo Please install Python 3.14 first.
start "" "https://www.python.org/downloads/windows/"
pause
exit /b 1

:venv_error
echo Could not create the Python environment.
pause
exit /b 1

:install_error
echo Could not install the dependencies.
pause
exit /b 1

:app_error
echo LOCAL KEYRACK could not start.
pause
exit /b 1
