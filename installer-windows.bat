@echo off
chcp 65001 >nul
REM Installe tout ce qu'il faut pour le projet (Windows).
REM Double-clic sur installer-windows.bat (ou dans un terminal, à la racine du projet)
REM On peut le relancer sans risque, il ne refait que ce qui manque.

cd /d "%~dp0"

REM 1. Python 3.11
py -3.11 --version >nul 2>&1
if errorlevel 1 (
  echo -^> Installation de Python 3.11...
  winget install -e --id Python.Python.3.11 --accept-package-agreements --accept-source-agreements
  if errorlevel 1 (
    echo.
    echo [ERREUR] Impossible d'installer Python automatiquement.
    echo Installe Python 3.11 depuis https://www.python.org/downloads/ puis relance installer-windows.bat
    pause
    exit /b 1
  )
  echo.
  echo Python 3.11 est installé. Ferme cette fenêtre et relance installer-windows.bat pour finir.
  pause
  exit /b 0
)

REM 2. L environnement Python du projet (dossier .venv) et les bibliothèques de requirements.txt
echo -^> Création de l'environnement Python dans .venv...
py -3.11 -m venv .venv || goto erreur
echo -^> Installation des bibliothèques (1 à 2 minutes)...
.venv\Scripts\python -m pip install --quiet --upgrade pip || goto erreur
.venv\Scripts\python -m pip install --quiet -r requirements.txt || goto erreur

REM 3. Les gros fichiers qui ne sont pas sur GitHub (trop lourds) : on les télécharge
REM    curl reprend là où il s'était arrêté si le téléchargement a été coupé (-C -)
set "MODELE=autre\rover\d1-Omni-2B-Q8_0.gguf"
if exist "%MODELE%" goto modele_ok
echo -^> Téléchargement du modèle IA d1-Omni-2B, 1,8 Go, quelques minutes...
curl -L --fail -C - -o "%MODELE%.part" "https://huggingface.co/LiquidAI/d1-Omni-2B-GGUF/resolve/main/d1-Omni-2B-Q8_0.gguf" || goto erreur
move /y "%MODELE%.part" "%MODELE%" >nul || goto erreur
:modele_ok

REM Le modèle Whisper (l'IA qui écrit ce qu'on dit au micro) : 4 fichiers, 480 Mo
set "WHISPER=autre\micro\whisper-small"
if not exist "%WHISPER%" mkdir "%WHISPER%"
for %%F in (config.json tokenizer.json vocabulary.txt model.bin) do (
  if not exist "%WHISPER%\%%F" (
    echo -^> Téléchargement du modèle IA Whisper : %%F...
    curl -L --fail -C - -o "%WHISPER%\%%F.part" "https://huggingface.co/Systran/faster-whisper-small/resolve/main/%%F" || goto erreur
    move /y "%WHISPER%\%%F.part" "%WHISPER%\%%F" >nul || goto erreur
  )
)

REM 4. Vérification : on lance les tests de chaque partie
echo -^> Vérification...
.venv\Scripts\python autre\rover\test_fingers.py || goto erreur
.venv\Scripts\python autre\micro\test_micro.py || goto erreur
.venv\Scripts\python chapitre-1-science\atomes\test_atomes.py || goto erreur
REM (ajouter ici les tests des prochaines parties)

echo.
echo [OK] Tout est installé. Pour lancer : double-clic sur lancer-windows.bat
pause
exit /b 0

:erreur
echo.
echo [ERREUR] L'installation a échoué : lis le message au-dessus.
pause
exit /b 1
