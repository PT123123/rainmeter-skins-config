@echo off
rem Start the VigorHub data bridge in the background (no console window).
rem Put a shortcut to this file in shell:startup if you want it auto-started.

set "PYW=C:\Users\ted\.workbuddy\binaries\python\versions\3.13.12\pythonw.exe"
if not exist "%PYW%" set "PYW=pythonw"

start "" /B "%PYW%" "%~dp0@Resources\vigorhub_bridge.py"
echo VigorHub bridge started.
