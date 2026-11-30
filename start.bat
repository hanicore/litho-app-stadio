@echo off
cd /d "%~dp0backend"
set PY=python
if exist "%~dp0venv3d\Scripts\python.exe" set PY="%~dp0venv3d\Scripts\python.exe"
rem After the models are downloaded, never go online for them (the app then works offline).
if exist "%~dp0models_ready.txt" (
  set HF_HUB_OFFLINE=1
  set TRANSFORMERS_OFFLINE=1
)
echo Starting Hani 3D Studio... keep this window open. Close it to stop.
start "" cmd /c "timeout /t 4 >nul & start http://127.0.0.1:8000"
%PY% -m uvicorn main:app
pause


