@echo off
cd /d "%~dp0"
python -m venv .venv || goto :fail
.venv\Scripts\python.exe -m pip install -r requirements.txt || goto :fail
.venv\Scripts\python.exe -m playwright install chromium || goto :fail
if not exist .env copy .env.example .env
.venv\Scripts\python.exe -m pytest -q || goto :fail
echo.
echo Setup complete. Add your LLM_API_KEY in the file that opens, save it, then run run.bat
notepad .env
pause
exit /b 0
:fail
echo.
echo Setup failed. Copy the error shown above.
pause
exit /b 1
