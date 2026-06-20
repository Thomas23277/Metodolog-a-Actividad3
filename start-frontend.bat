@echo off
title activia-trace - Frontend
echo.
echo === activia-trace: Frontend ===
echo.
echo   URL: http://localhost:5173
echo   (proxy inverso a backend en :8000)
echo.
echo Presiona Ctrl+C para detener
echo ==========================================
echo.

cd /d "%~dp0frontend"

if not exist "node_modules" (
  echo [Frontend] Instalando dependencias...
  call npm install
  if errorlevel 1 (
    echo ERROR: No se pudieron instalar las dependencias.
    pause
    exit /b 1
  )
)

echo [Frontend] Iniciando dev server...
echo.
npm run dev

:: Si npm run dev falla
echo.
echo ERROR: No se pudo iniciar el frontend.
pause
