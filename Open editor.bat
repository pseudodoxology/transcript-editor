@echo off
rem Drop an episode folder (one made by prep.py) on this file, or give its path:  "Open editor.bat" C:\path\to\episode
cd /d "%~dp0"
if "%~1"=="" (set /p EP=Episode folder: ) else (set EP=%~1)
start "" http://127.0.0.1:8790/
python server.py "%EP%"
