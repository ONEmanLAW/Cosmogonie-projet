@echo off
chcp 65001 >nul
REM Lance le dashboard et l'ouvre dans le navigateur (Windows).
REM Double-clic sur lancer-windows.bat. Pour arrêter : fermer la fenêtre (ou Ctrl+C).

cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
  echo [ERREUR] Pas encore installé : lance d'abord installer-windows.bat
  pause
  exit /b 1
)

REM ouvre la page 2 secondes après le démarrage
start "" /b cmd /c "timeout /t 2 >nul & start http://localhost:8000"
.venv\Scripts\python dashboard\serveur.py
pause
