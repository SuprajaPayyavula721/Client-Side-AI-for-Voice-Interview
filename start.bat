@echo off
echo ============================================
echo  SecureAI Guardian - Starting...
echo ============================================

cd /d "%~dp0backend"

:: Install dependencies if not already installed
pip show groq >nul 2>&1 || (
    echo [INFO] Installing dependencies...
    pip install -r requirements.txt
)

echo.
echo [OK] Starting server at http://localhost:8000
echo [OK] Press Ctrl+C to stop
echo.

python -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload
