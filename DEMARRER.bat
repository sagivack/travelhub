@echo off
setlocal EnableExtensions DisableDelayedExpansion
title TravelHub - demarrage
cd /d "%~dp0"
set "BACK=%~dp0TravelHub"
set "FRONT=%~dp0travelhub-frontend"
set "PY=%BACK%\.venv\Scripts\python.exe"

rem Reglages pour un usage local ; ils priment sur ceux du fichier .env
set "DJANGO_DEBUG=True"
set "DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1"
set "THROTTLE_ANON=1000/hour"

echo.
echo  === TravelHub ===
echo  La premiere fois, l'installation prend quelques minutes.
echo.

if not exist "%BACK%\manage.py" goto err_zip
if not exist "%FRONT%\package.json" goto err_zip
if not exist "%~dp0configurer.py" goto err_zip

echo [1/6] Verification de Python et de Node.js
set "PYCMD=python"
python -c "import sys; sys.exit(sys.version_info < (3, 10))" >nul 2>&1
if not errorlevel 1 goto python_ok
set "PYCMD=py -3"
py -3 -c "import sys; sys.exit(sys.version_info < (3, 10))" >nul 2>&1
if errorlevel 1 goto err_python
:python_ok
node -e "const [a,b]=process.versions.node.split('.').map(Number); process.exit(a*100+b>=2009?0:1)" >nul 2>&1
if errorlevel 1 goto err_node

netstat -an | findstr /r /c:":8000 .*LISTENING" >nul 2>&1
if not errorlevel 1 goto err_port8000
netstat -an | findstr /r /c:":3000 .*LISTENING" >nul 2>&1
if not errorlevel 1 goto err_port3000

echo [2/6] Installation du backend
cd /d "%BACK%"
if exist "%PY%" goto venv_ok
%PYCMD% -m venv .venv
if errorlevel 1 goto err_pip
:venv_ok
"%PY%" -m pip install --quiet --disable-pip-version-check -r requirements.txt
if errorlevel 1 goto err_pip

echo [3/6] Configuration du backend
"%PY%" "%~dp0configurer.py" backend "%BACK%\.env"
if errorlevel 1 goto capture

echo [4/6] Preparation de la base de donnees
"%PY%" manage.py migrate --verbosity 0
if errorlevel 1 goto err_db
rem Les voyages de demonstration sont crees une seule fois
"%PY%" manage.py shell -c "import sys; from trips.models import Trip; sys.exit(0 if Trip.objects.filter(title='Escapade en Europe').exists() else 3)" >nul 2>&1
if not errorlevel 1 goto seed_ok
"%PY%" manage.py seed_demo >nul
if errorlevel 1 goto err_db
:seed_ok

echo [5/6] Installation du front-end
cd /d "%FRONT%"
"%PY%" "%~dp0configurer.py" frontend "%FRONT%\.env.local"
if errorlevel 1 goto capture
if exist "node_modules\.installation_terminee" goto npm_ok
call npm install --no-audit --no-fund
if errorlevel 1 goto err_npm
(echo ok)>"node_modules\.installation_terminee"
:npm_ok

echo [6/6] Demarrage
start "TravelHub backend - ne pas fermer" /d "%BACK%" cmd /k ".venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000"
start "TravelHub front-end - ne pas fermer" /d "%FRONT%" cmd /k "npm run dev"
set /a TRIES=0
:wait
set /a TRIES+=1
if %TRIES% gtr 90 goto err_start
ping -n 2 127.0.0.1 >nul
curl -s -o nul --max-time 20 http://127.0.0.1:8000/swagger/
if errorlevel 1 goto wait
curl -s -o nul --max-time 20 http://localhost:3000/connexion
if errorlevel 1 goto wait

start "" http://localhost:3000
echo.
echo  C'est pret ! L'application s'ouvre dans ton navigateur.
echo     Adresse       : http://localhost:3000
echo     Utilisateur   : alice
echo     Mot de passe  : Demo12345!
echo.
echo  Pour arreter l'application, ferme les deux autres fenetres noires.
goto end

:err_zip
echo  ERREUR : les dossiers du projet sont introuvables.
echo  Ferme cette fenetre, fais un clic droit sur le zip, choisis "Extraire tout",
echo  puis double-clique sur DEMARRER dans le dossier extrait.
goto end
:err_python
echo  ERREUR : Python 3.10 ou plus recent est introuvable.
echo  Installe-le depuis https://www.python.org/downloads/ en cochant "Add python.exe to PATH".
goto end
:err_node
echo  ERREUR : Node.js est introuvable ou trop ancien.
echo  Installe la version LTS depuis https://nodejs.org/ puis recommence.
goto end
:err_port8000
echo  ERREUR : un programme utilise deja le port 8000, surement un ancien Django.
echo  Ferme les autres fenetres noires, puis recommence.
goto end
:err_port3000
echo  ERREUR : un programme utilise deja le port 3000.
echo  Si TravelHub est deja lance, ouvre http://localhost:3000
echo  Sinon, ferme les autres fenetres noires, puis recommence.
goto end
:err_pip
echo.
echo  ERREUR : l'installation du backend a echoue. Verifie ta connexion Internet.
goto capture
:err_db
echo.
echo  ERREUR : la base de donnees ne repond pas ou refuse la connexion.
echo   - PostgreSQL est-il demarre ? Touche Windows, tape "services", cherche "postgresql",
echo     clic droit, Demarrer.
echo   - Sinon, supprime TravelHub\.env ici et le dossier %%LOCALAPPDATA%%\TravelHub, puis recommence.
goto capture
:err_npm
echo.
echo  ERREUR : l'installation du front-end a echoue. Verifie ta connexion Internet.
goto capture
:err_start
echo.
echo  ERREUR : l'application met trop de temps a demarrer.
echo  Regarde les messages dans les deux autres fenetres noires.
:capture
echo  Si ca bloque encore, envoie une capture de cette fenetre a Claude.
:end
echo.
pause
