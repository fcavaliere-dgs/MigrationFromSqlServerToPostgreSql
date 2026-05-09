@echo off
echo Setup per Migrazione Database A to C
echo =====================================

echo 1. Verifica se Python e' installato...
python --version >nul 2>&1
if errorlevel 1 (
    echo ERRORE: Python non e' installato. Scaricalo da https://www.python.org/downloads/
    pause
    exit /b 1
)

echo Python trovato.

echo 2. Installazione dipendenze...
pip install -r requirements.txt

if errorlevel 1 (
    echo ERRORE: Installazione dipendenze fallita.
    pause
    exit /b 1
)

echo Setup completato! Ora configura i file JSON e esegui gli script.
pause