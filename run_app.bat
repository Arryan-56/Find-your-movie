@echo off
echo Starting Find Your Movie...
echo.

REM Start the Flask API server in its own new window
start "API Server" cmd /k python api_server.py

REM Give it a couple seconds to boot up before starting the frontend
timeout /t 3 /nobreak > nul

REM Start the Streamlit app in this window - opens your browser automatically
streamlit run app.py

pause
