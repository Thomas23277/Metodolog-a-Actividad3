@echo off
title activia-trace - Backend
echo.
echo === activia-trace: Backend ===
echo.

:: ── 1. Check if Docker daemon is actually running ──
docker info >nul 2>&1
if %errorlevel% equ 0 (
  echo [Docker] Daemon detectado. Levantando postgres + api...
  docker compose up -d postgres api
  if errorlevel 1 (
    echo [Docker] Fallo. Revisa que Docker Desktop este corriendo y proba de nuevo.
    pause
    exit /b 1
  )
  echo.
  echo   API:       http://localhost:8000
  echo   Docs:      http://localhost:8000/docs
  echo   Health:    http://localhost:8000/health
  echo.
  echo Para ver logs: docker compose logs -f api
  echo Para detener:  docker compose down
  echo.
  pause
  exit /b 0
)

:: ── 2. Fallback: modo local con .venv ──
echo [Docker] No disponible. Usando modo local...
echo.

cd /d "%~dp0backend"

if not exist ".venv" (
  echo [Local] Creando entorno virtual...
  python -m venv .venv
  if errorlevel 1 (
    echo ERROR: No se pudo crear el entorno virtual. Instala Python 3.13+.
    pause
    exit /b 1
  )
)

echo [Local] Activando entorno virtual...
call ".venv\Scripts\activate.bat"

:: Asegurarse de que las dependencias esten instaladas
echo [Local] Verificando dependencias...
pip show uvicorn >nul 2>&1
if errorlevel 1 (
  echo [Local] Instalando dependencias...
  pip install -e .
  if errorlevel 1 (
    echo ERROR: No se pudieron instalar las dependencias.
    pause
    exit /b 1
  )
)

echo [Local] Iniciando uvicorn en http://localhost:8000 ...
echo.
uvicorn app.main:create_app --host 0.0.0.0 --port 8000 --reload --factory

:: Si uvicorn falla, mostrar error
echo.
echo ERROR: No se pudo iniciar el servidor. Verifica que PostgreSQL este corriendo en puerto 5432.
pause
