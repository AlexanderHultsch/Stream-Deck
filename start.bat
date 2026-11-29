@echo off
fltmc >nul 2>nul
if not errorlevel 1 goto admin
echo Requesting administrator rights...
if "%~1"=="" goto elevate_noargs
powershell -NoProfile -Command "Start-Process -FilePath '%~f0' -ArgumentList '%*' -Verb RunAs"
goto elevated
:elevate_noargs
powershell -NoProfile -Command "Start-Process -FilePath '%~f0' -Verb RunAs"
:elevated
if errorlevel 1 goto denied
exit /b
:denied
echo Administrator rights were not granted. The Stream Deck server was not started.
pause
exit /b

:admin
cd /d "%~dp0"
where py >nul 2>nul
if not errorlevel 1 goto usepy
where python >nul 2>nul
if not errorlevel 1 goto usepython
echo Python 3 not found.
echo Install it from https://www.python.org/downloads/ and tick "Add python.exe to PATH".
goto wait

:usepy
py -3 app\server.py %*
goto stopped

:usepython
python app\server.py %*

:stopped
echo.
echo The Stream Deck server has stopped.

:wait
pause
