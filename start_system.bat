@echo off
echo ========================================================
echo   Starting Hospital Queue AI System (Kafka-Lite Mode)
echo ========================================================

echo 1. Launching Simulation (Producer)...
start "1. Simulation (Producer)" cmd /k "python simulation.py"

echo 2. Launching AI Connector (Consumer)...
timeout /t 2 >nul
start "2. AI Connector (Consumer)" cmd /k "python direct_db_connector.py hospital_a_config.json"

echo 3. Launching Dashboard (Viewer)...
timeout /t 2 >nul
start "3. Dashboard" cmd /k "streamlit run dashboard.py"

echo ========================================================
echo   System Started! 
echo   Please check the opened windows.
echo ========================================================
pause
