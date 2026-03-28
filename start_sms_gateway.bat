@echo off
cd /d "%~dp0"
echo Starting SMS Gateway Application...

:: First try to run using streamlit directly (if it's in PATH)
streamlit run app.py --server.port 8501 --server.address localhost --server.baseUrlPath=/sms-gateway --server.headless=true --browser.serverAddress=localhost 2>NUL
if %errorlevel% equ 0 goto end

:: If streamlit fails, try using full python path from our winget install
echo Streamlit not found in PATH, falling back to LocalAppData Python install...
"%LOCALAPPDATA%\Programs\Python\Python311\python.exe" -m streamlit run app.py --server.port 8501 --server.address localhost --server.baseUrlPath=/sms-gateway --server.headless=true --browser.serverAddress=localhost

if %errorlevel% neq 0 (
    echo.
    echo --------------------------------------------------------
    echo ERROR: Failed to start the application.
    echo Please ensure Python and Streamlit are installed properly.
    echo --------------------------------------------------------
    pause
)

:end