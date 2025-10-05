@echo off
echo Starting NASA Earth Dashboard...
echo.

echo Starting Backend Server...
start "Backend" cmd /k "cd backend && uvicorn main:app --reload --host 0.0.0.0 --port 8000"

echo Waiting for backend to start...
timeout /t 5 /nobreak >nul

echo Starting Frontend Development Server...
start "Frontend" cmd /k "cd frontend && npm run dev -- --port 5173"

echo.
echo Both servers are starting...
echo Backend: http://localhost:8000
echo Frontend: http://localhost:5173
echo.
echo Press any key to exit...
pause >nul