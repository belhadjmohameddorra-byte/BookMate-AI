@echo off
cd /d "%~dp0"
set PYTHONUTF8=1
echo Installation des dependances de l interface (une seule fois)...
python -m pip install -q fastapi uvicorn
echo.
echo BookMate AI demarre sur http://127.0.0.1:8000
python server.py
pause
