@echo off
REM Batch wrapper to run main.py with the correct Python executable and log output
"C:\Program Files\Python312\python.exe" "E:\Synop_work\main.py" >> "E:\Synop_work\run_main.log" 2>&1
exit /b %ERRORLEVEL%
