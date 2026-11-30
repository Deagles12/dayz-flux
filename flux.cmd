@echo off
setlocal
set "FLUX_ROOT=%~dp0"
python "%FLUX_ROOT%tools\cli\flux_cli\main.py" %*
exit /b %errorlevel%
