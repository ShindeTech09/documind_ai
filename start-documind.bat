@echo off
setlocal

cd /d "%~dp0"
set "DOCUMIND_ROOT=%~dp0"

echo Creating or updating the DocuMind desktop shortcut...
powershell.exe -NoProfile -ExecutionPolicy Bypass -Command "$root=$env:DOCUMIND_ROOT.TrimEnd('\'); $icon=Join-Path $root 'assets\documind.ico'; if (-not (Test-Path $icon)) { throw 'DocuMind icon is missing.' }; $desktop=[Environment]::GetFolderPath('Desktop'); $link=(New-Object -ComObject WScript.Shell).CreateShortcut((Join-Path $desktop 'DocuMind AI.lnk')); $link.TargetPath=Join-Path $root 'start-documind.bat'; $link.WorkingDirectory=$root; $link.IconLocation=$icon+',0'; $link.Description='Launch your private, local DocuMind AI workspace'; $link.Save()"
if errorlevel 1 echo Warning: Could not create the desktop shortcut. Continuing startup.

if not exist "backend\.venv\Scripts\python.exe" (
    echo Creating the Python virtual environment...
    py -3.14 -m venv backend\.venv
)

if not exist "frontend\node_modules" (
    echo Installing frontend dependencies...
    cd frontend
    call npm install
    cd ..
)

echo Building the FastAPI-served frontend...
cd frontend
call npm run build
cd ..

echo Checking backend dependencies...
backend\.venv\Scripts\python.exe -m pip show fastapi >nul 2>&1
if errorlevel 1 (
    echo Installing backend dependencies...
    backend\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
)

where ollama >nul 2>&1
if not errorlevel 1 (
    echo Checking Ollama chat and embedding models...
    ollama pull gemma3:4b
    ollama pull nomic-embed-text
)

start "DocuMind Backend" /D "%~dp0" cmd /k "backend\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --reload --port 8000"
timeout /t 5 /nobreak >nul
start "" "http://localhost:8000"

endlocal
