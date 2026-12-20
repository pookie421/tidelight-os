@echo off
setlocal
title Build Tidelight OS
where wsl.exe >nul 2>&1 || goto setup
wsl.exe -d Ubuntu-26.04 --exec /bin/true >nul 2>&1 || goto setup
wsl.exe -d Ubuntu-26.04 --cd "%~dp0." --exec /bin/bash ./build.sh || goto failed
echo.
echo Build verified. Open the dist folder next to build.bat.
pause
exit /b 0

:setup
echo Install Ubuntu in WSL 2 once. Run this in PowerShell as Administrator:
echo     wsl --install -d Ubuntu-26.04
echo Restart if prompted, open Ubuntu-26.04, create your Linux user, then retry.
goto done

:failed
echo Build failed. Review the error above and see docs\development\build.md.
:done
pause
exit /b 1
