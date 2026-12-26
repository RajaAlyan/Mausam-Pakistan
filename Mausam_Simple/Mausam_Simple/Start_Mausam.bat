@echo off
setlocal
title Mausam - Pakistan
cd /d "%~dp0Project"
if not exist "app.py" goto extract
set "ENV=%LOCALAPPDATA%\MausamSimple\env-1"
set "PY=%ENV%\Scripts\python.exe"
set "PYTHONDONTWRITEBYTECODE=1"
echo The dashboard opens automatically. Press N for the training notebook.
choice /C AN /T 4 /D A /M "A = App, N = Notebook"
set "MODE=%ERRORLEVEL%"
if exist "%PY%" goto install
echo First setup. Python 3.12 and internet recommended.
for %%P in (3.12 3.11 3.13) do (
    py -%%P -c "import sys" >nul 2>&1
    if not errorlevel 1 (
        py -%%P -m venv "%ENV%"
        if not errorlevel 1 goto install
    )
)
python -c "import sys;sys.exit(0 if (3,11) <= sys.version_info[:2] <= (3,13) else 1)" >nul 2>&1
if errorlevel 1 goto missing
python -m venv "%ENV%"
if errorlevel 1 goto problem
:install
if exist "%ENV%\ready.txt" goto run
"%PY%" -m pip install --disable-pip-version-check streamlit==1.52.2 numpy==2.3.5 pandas==2.2.3 scikit-learn==1.8.0 scipy==1.17.0 joblib==1.5.3
if errorlevel 1 goto problem
echo Ready> "%ENV%\ready.txt"
:run
if "%MODE%"=="2" goto train
echo Keep this window open. Press Ctrl+C to stop.
"%PY%" -m streamlit run app.py --server.address=127.0.0.1 --server.headless=false --browser.serverAddress=127.0.0.1 --browser.gatherUsageStats=false --theme.base=light
if errorlevel 1 goto problem
exit /b 0
:train
if exist "%ENV%\Scripts\jupyter-lab.exe" goto lab
"%PY%" -m pip install jupyterlab ipykernel streamlit==1.52.2 numpy==2.3.5 pandas==2.2.3 scikit-learn==1.8.0 scipy==1.17.0 joblib==1.5.3
if errorlevel 1 goto problem
:lab
"%PY%" -m jupyterlab Train_Weather.ipynb
if errorlevel 1 goto problem
exit /b 0
:extract
echo Please extract the full ZIP. Keep the Project folder beside this launcher.
pause
exit /b 1
:missing
echo Install Python 3.12 64-bit from https://www.python.org/downloads/windows/
echo Enable Add Python to PATH, then double-click this file again.
pause
exit /b 1
:problem
echo Please check the error message above.
pause
exit /b 1
