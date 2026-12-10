@echo off
setlocal
set "POSTMAN_EXE=%LOCALAPPDATA%\Postman\Postman.exe"
if not exist "%POSTMAN_EXE%" (
  echo No se encontro Postman Desktop en "%POSTMAN_EXE%".
  echo Instala Postman o inicia la aplicacion desde el menu Inicio.
  pause
  exit /b 1
)
start "Postman Desktop - Xixi FC" "%POSTMAN_EXE%"
