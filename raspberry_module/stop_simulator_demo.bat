@echo off
REM Stops the workshop demo simulator (kills only python processes running
REM sensor_simulator.py; other python processes are untouched).
powershell -NoProfile -Command "Get-CimInstance Win32_Process -Filter \"Name='python.exe'\" | Where-Object { $_.CommandLine -like '*sensor_simulator.py*' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }"
schtasks /End /TN "SAS_Demo_Simulator" >nul 2>&1
