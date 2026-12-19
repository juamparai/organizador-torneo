@echo off
setlocal
cd /d "%~dp0"
py -m pip install --upgrade pip
if errorlevel 1 goto error
py -m pip install -r requirements-build.txt
if errorlevel 1 goto error
py -m PyInstaller --noconfirm --clean torneo.spec
if errorlevel 1 goto error
echo.
echo Listo: dist\GestorTorneo.exe
exit /b 0

:error
echo.
echo Ocurrio un error durante la compilacion.
exit /b 1
