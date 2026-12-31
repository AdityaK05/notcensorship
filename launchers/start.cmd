@echo off
setlocal DisableDelayedExpansion
cd /d "%~dp0"
set "APP=.notcensorship"
if exist "%APP%\Scripts\notcensorship.exe" goto run

if not exist "notcensorship-*.whl" (
  echo The !Censorship .whl file must be next to this script.
  pause
  exit /b 1
)
set "PY=py -3"
%PY% -c "import sys; sys.exit(sys.version_info < (3, 11))" >nul 2>nul && goto install
set "PY=python"
%PY% -c "import sys; sys.exit(sys.version_info < (3, 11))" >nul 2>nul && goto install
echo !Censorship needs Python 3.11 or newer: https://www.python.org/downloads/
pause
exit /b 1

:install
echo Setting up !Censorship. This happens once and needs the internet...
%PY% -m venv "%APP%" || goto failed
for %%W in (notcensorship-*.whl) do "%APP%\Scripts\python.exe" -m pip install --quiet "%%W" || goto failed

:run
"%APP%\Scripts\python.exe" -m notcensorship %*
if errorlevel 1 pause
exit /b %errorlevel%

:failed
rmdir /s /q "%APP%"
echo Setup failed. Check the message above and your internet connection.
pause
exit /b 1
