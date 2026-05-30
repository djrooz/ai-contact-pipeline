@echo off
cd /d "%~dp0frontend"
echo Installing dependencies...
call npm install
echo.
echo Starting frontend on http://localhost:3000
echo.
call npm start
pause
