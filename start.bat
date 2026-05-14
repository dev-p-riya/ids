@echo off
title IDS — Intrusion Detection System
color 0A

echo.
echo  ==========================================
echo   IDS — Graph-based Intrusion Detection
echo  ==========================================
echo.

echo  [1/2] Starting backend server...
cd backend
start "IDS Backend" cmd /k "venv\Scripts\activate && uvicorn main:app --reload"
cd ..

timeout /t 5 /nobreak >nul

echo  [2/2] Starting frontend...
cd frontend
start "IDS Frontend" cmd /k "npm run dev"
cd ..

timeout /t 4 /nobreak >nul

echo.
echo  ==========================================
echo   System is starting up...
echo   Backend:  http://localhost:8000
echo   Frontend: http://localhost:5173
echo  ==========================================
echo.

timeout /t 3 /nobreak >nul
start http://localhost:5173

echo  Press any key to exit this window...
pause >nul