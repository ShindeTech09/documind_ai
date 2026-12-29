@echo off
setlocal

cd /d "%~dp0"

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
