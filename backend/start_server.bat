@echo off
cd /d e:\xy-python-code\goofish_collector_project\backend
e:\xy-python-code\goofish_collector_project\.venv\Scripts\uvicorn.exe main:app --host 0.0.0.0 --port 8765
pause