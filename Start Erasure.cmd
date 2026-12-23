@echo off
cd /d "%~dp0"
uv run --locked --python 3.12 --extra demo --extra test python -m demo.web --open
if errorlevel 1 pause
