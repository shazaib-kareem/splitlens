@echo off
setlocal
pushd "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Creating a local Python environment. Requires Python 3.10 or newer.
  where py >nul 2>&1
  if errorlevel 1 (
    python -m venv .venv
  ) else (
    py -3 -m venv .venv
  )
  if errorlevel 1 goto failed
)
".venv\Scripts\python.exe" -c "import PIL; assert tuple(map(int,PIL.__version__.split('.')[:2])) >= (12,2)" >nul 2>&1
if errorlevel 1 (
  echo Installing Pillow into .venv. Internet is required for setup.
  ".venv\Scripts\python.exe" -m pip install "Pillow>=12.2"
  if errorlevel 1 goto failed
)
".venv\Scripts\python.exe" -m splitlens.desktop
if errorlevel 1 goto failed
popd
exit /b 0
:failed
echo Check your Python installation and connection. See README.md for manual setup.
pause
popd
exit /b 1
