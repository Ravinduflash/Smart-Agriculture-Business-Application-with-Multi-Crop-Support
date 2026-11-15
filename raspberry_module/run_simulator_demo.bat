@echo off
REM Launches the live sensor simulator for the DoA workshop demo.
REM Sends one reading every 30 s to Firestore until stopped.
cd /d "D:\lectures\Research\SAS\SAS\Smart-Agriculture-Business-Application-with-Multi-Crop-Support\raspberry_module"
set PYTHONIOENCODING=utf-8
python -u sensor_simulator.py >> sim_workshop.log 2>&1
