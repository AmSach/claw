@echo off
setlocal enabledelayedexpansion
:: Claw Windows Installer v1.0
:: Run as Administrator for best results

echo ================================================
echo   Claw - Local AI Computer
echo   Windows Installer
echo ================================================
echo.

:: Check Python
python --version >nul 2>&1
if %ERRORLEVEL% neq 0 (
    echo [ERROR] Python not found.
    echo Please install Python 3.10+ from https://python.org
    echo Make sure to check "Add Python to PATH"
    pause
    exit /b 1
)

:: Detect OS
echo [1/6] Detecting system...
if "%PROCESSOR_ARCHITECTURE%"=="AMD64" (set ARCH=amd64) else (set ARCH=arm64)
echo        Architecture: %ARCH%

:: Create install dir
set INSTALL_DIR=%USERPROFILE%\.claw
echo [2/6] Creating installation directory...
if not exist "%INSTALL_DIR%" mkdir "%INSTALL_DIR%"
echo        Installed to: %INSTALL_DIR%

:: Install Python packages
echo [3/6] Installing Python dependencies...
pip install anthropic openai groq cerebras playwright flask flask-cors python-dotenv 2>nul
if %ERRORLEVEL% neq 0 (
    echo [WARNING] Some packages failed. Trying individual install...
    pip install anthropic 2>nul
    pip install openai 2>nul
    pip install playwright 2>nul
    pip install flask flask-cors 2>nul
)

:: Install browser
echo [4/6] Installing Chromium browser (Playwright)...
python -m playwright install chromium --with-deps >nul 2>&1
if %ERRORLEVEL% neq 0 (
    echo [WARNING] Browser install failed. Run manually: python -m playwright install chromium
)

:: Create workspace
echo [5/6] Setting up workspace...
if not exist "%USERPROFILE%\claw_workspace" mkdir "%USERPROFILE%\claw_workspace"

:: Create shortcuts
echo [6/6] Creating shortcuts...
set SCRIPTS_DIR=%USERPROFILE%\.claw\scripts
if not exist "%SCRIPTS_DIR%" mkdir "%SCRIPTS_DIR%"

:: Create run script
echo @echo off > "%SCRIPTS_DIR%\claw.bat"
echo python "%~dp0..\claw.py" %%* >> "%SCRIPTS_DIR%\claw.bat"

:: Create server script
echo @echo off > "%SCRIPTS_DIR%\claw-server.bat"
echo python "%~dp0..\run_server.py" %%* >> "%SCRIPTS_DIR%\claw-server.bat"

:: Add to PATH
setx PATH "%PATH%;%SCRIPTS_DIR%" >nul 2>&1

echo.
echo ================================================
echo   Installation Complete!
echo ================================================
echo.
echo Quick start:
echo   claw config add anthropic YOUR_API_KEY
echo   claw chat
echo   claw-server.bat    [to start web UI]
echo.
echo Web UI: http://localhost:3131
echo.
echo NOTE: Close and reopen your terminal for 'claw' command to work.
echo.
pause
