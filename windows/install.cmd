@echo off
rem Run as Administrator
rem Stop if not running as Administrator
fltmc >nul 2>&1
if errorlevel 1 (
    echo Error: run this file as Administrator.
    pause
    exit /b 1
)


rem Set this to your python.exe (find it with: where python)
set "PY=C:\Path\to\your\python.exe"

rem Auto find python.exe is yet to be tested
rem rem Find python.exe automatically
rem set "PY="
rem for /f "delims=" %%P in ('py -3 -c "import sys; print(sys.executable)"') do set "PY=%%P"
rem if not defined PY (
rem     echo Error: Python was not found.
rem     pause
rem    exit /b 1
rem )

rem Stop if the Python path is wrong
if not exist "%PY%" (
    echo Error: set PY to your python.exe at the top of this file.
    pause
    exit /b 1
)



rem Install the MQTT library into that same Python
"%PY%" -m pip install paho-mqtt



rem Copy the script and your settings to C:\pcboot
if not exist "%~dp0..\pcboot.json" (
    echo Error: create pcboot.json from pcboot.example.json first.
    pause
    exit /b 1
)
if not exist C:\pcboot mkdir C:\pcboot
copy /y "%~dp0..\pcboot.py" C:\pcboot\
copy /y "%~dp0..\pcboot.json" C:\pcboot\





rem Run the script at every boot, as SYSTEM
schtasks /create /tn pcboot /tr "\"%PY%\" C:\pcboot\pcboot.py" /sc onstart /ru SYSTEM /rl highest /f



rem Remove the 3-day time limit
powershell -Command "Set-ScheduledTask -TaskName pcboot -Settings (New-ScheduledTaskSettingsSet -ExecutionTimeLimit 0)"



rem Start it now, so no reboot is needed
schtasks /run /tn pcboot
pause