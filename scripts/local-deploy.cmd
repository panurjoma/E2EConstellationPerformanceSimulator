@echo off
rem Local deployment of the E2EPS demo on Windows (ADR-E2EPS-048): installs .venv and frontend\node_modules,
rem then runs the API and the frontend. Options are passed to local-deploy.ps1, for example -InstallOnly.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0local-deploy.ps1" %*
exit /b %ERRORLEVEL%
