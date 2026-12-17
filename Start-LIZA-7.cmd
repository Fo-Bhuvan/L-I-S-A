@echo off
cd /d "%~dp0"
where py >nul 2>&1
if errorlevel 1 (
  python LIZA7.pyw
) else (
  py -3 LIZA7.pyw
)
if errorlevel 1 pause
