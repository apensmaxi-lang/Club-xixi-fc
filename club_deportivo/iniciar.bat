@echo off
setlocal
cd /d "%~dp0"
set "PROJECT_PYTHON=%~dp0..\venv\Scripts\python.exe"
if not exist "%PROJECT_PYTHON%" (
    echo Falta el entorno virtual. Sigue primero los pasos de README.md.
    pause
    exit /b 1
)
if "%DB_HOST%"=="" set "DB_HOST=127.0.0.1"
if "%DB_PORT%"=="" set "DB_PORT=3306"
echo Aplicando migraciones con XAMPP en %DB_HOST%:%DB_PORT%...
"%PROJECT_PYTHON%" manage.py migrate
if errorlevel 1 (
    echo Revisa que MySQL/MariaDB de XAMPP este iniciado y exista club_deportivo_db.
    pause
    exit /b 1
)
"%PROJECT_PYTHON%" manage.py runserver 127.0.0.1:8001
endlocal
