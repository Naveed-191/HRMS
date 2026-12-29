@echo off
cd /d "%~dp0"
py -m streamlit run app.py --server.address 127.0.0.1
if errorlevel 1 pause
