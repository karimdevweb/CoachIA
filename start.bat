@echo off
if not "%COMSPEC%" == "%SystemRoot%\system32\cmd.exe" (
    %SystemRoot%\system32\cmd.exe /c "%~f0" %*
    exit /b
)

net session >nul 2>&1
if %errorLevel% neq 0 (
    powershell -Command "Start-Process 'cmd.exe' -ArgumentList '/c \"%~f0\"' -Verb RunAs"
    exit /b
)

cd /d "%~dp0"

:: Python + venv
python --version >nul 2>&1
if %errorLevel% neq 0 (
    echo [ERROR] Python not found. Please install Python 3.10+
    pause
    exit /b
)

if not exist "app\.coach_env\Scripts\activate.bat" (
    echo [SETUP] Creating virtual environment...
    python -m venv app\.coach_env
)
call app\.coach_env\Scripts\activate.bat

if not exist "app\.coach_env\Scripts\uvicorn.exe" (
    echo [SETUP] Installing dependencies...
    pip install -r app\requirements.txt
)

:: Ollama
ollama --version >nul 2>&1
if %errorLevel% neq 0 (
    echo [SETUP] Installing Ollama...
    powershell -Command "Invoke-WebRequest -Uri 'https://ollama.com/download/OllamaSetup.exe' -OutFile '%TEMP%\OllamaSetup.exe'"
    start /wait %TEMP%\OllamaSetup.exe /S
)

:: Ollama service
tasklist /FI "IMAGENAME eq ollama.exe" 2>nul | find "ollama.exe" >nul
if %errorLevel% neq 0 (
    echo [SETUP] Starting Ollama service...
    start /min cmd /c ollama serve
    timeout /t 5 /nobreak >nul
)

:: Models
echo [SETUP] Checking models...
ollama pull moondream
ollama pull mistral

:: Desktop shortcut
python "%~dp0app\create_shortcut.py"

