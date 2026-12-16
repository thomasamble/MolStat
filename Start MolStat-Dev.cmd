@echo off
setlocal
set "IVANTI=C:\Program Files (x86)\Ivanti\Workspace Control\pwrgate.exe"
if not exist "%IVANTI%" (
  echo Ivanti Workspace Control not found.
  pause
  exit /b 1
)
if not exist "%LOCALAPPDATA%\MolStat-Dev\repository\flow_dev_console.py" (
  echo Development console not found.
  pause
  exit /b 1
)
powershell.exe -NoProfile -Command "Set-Clipboard -Value 'import os, runpy; runpy.run_path(os.path.join(os.environ[''LOCALAPPDATA''], ''MolStat-Dev'', ''repository'', ''flow_dev_console.py''), run_name=''__main__'')'"
if errorlevel 1 (
  echo Clipboard setup failed.
  pause
  exit /b 1
)
start "" "%IVANTI%" 15694
echo Paste the command into a fresh Python FELLES session and press Enter.
pause
