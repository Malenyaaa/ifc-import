@echo off
rem IFC Import nach Allplan kopieren, ohne das Paket neu zu installieren. Einfach doppelklicken.
rem Ohne PowerShell (keine Ausfuehrungsrichtlinie noetig); entpackt wird mit tar.exe aus Windows.
rem
rem Quelle: IFC-Import.allep neben dieser Datei (python allep_bauen.py), sonst ..\_output\IFC-Import.allep.
rem Ziel:   der Usr-Ordner von Allplan aus allplan-pfad.txt neben dieser Datei:
rem           Zeile 1  Usr-Ordner, z. B.  \\server\allplan_daten_2027\Usr\kuerzel
rem           Zeile 2  (optional) Std-Ordner - dort werden nur alte Kopien von IFC Import geloescht,
rem                    weil Allplan Skripte zuerst in Std sucht.
rem         Fehlt die Datei, fragt das Skript nach dem Usr-Ordner und legt sie an.
rem Angefasst werden nur die drei Ordner IfcImport (Library, PythonPartsScripts, PythonPartsActionbar).
rem Allplan bitte vorher schliessen und danach neu starten.

setlocal EnableDelayedExpansion
set "HIER=%~dp0"
set "PFADE=%HIER%allplan-pfad.txt"
set "PAKET=%HIER%IFC-Import.allep"
if not exist "%PAKET%" set "PAKET=%HIER%..\_output\IFC-Import.allep"
if not exist "%PAKET%" (
    echo Kein Paket gefunden: IFC-Import.allep fehlt neben dieser Datei und in _output.
    echo Erst bauen: python -I -B allep_bauen.py  ^(OneDrive fertig synchronisiert?^)
    pause
    exit /b 1
)

set "USR="
set "STD="
if exist "%PFADE%" (
    set /a N=0
    for /f "usebackq delims=" %%Z in ("%PFADE%") do (
        set /a N+=1
        if !N!==1 set "USR=%%Z"
        if !N!==2 set "STD=%%Z"
    )
)
if not defined USR (
    echo Usr-Ordner von Allplan, z. B. \\server\allplan_daten_2027\Usr\kuerzel
    set /p "USR=Usr-Ordner: "
    if not defined USR ( echo Abgebrochen. & pause & exit /b 1 )
    > "%PFADE%" echo !USR!
    echo   gemerkt in allplan-pfad.txt
)
if not exist "%USR%\" (
    echo Usr-Ordner nicht erreichbar: %USR%
    echo Pfad in allplan-pfad.txt pruefen.
    pause
    exit /b 1
)

echo IFC Import nach Allplan
echo Paket: %PAKET%
echo Ziel:  %USR%
if defined STD echo Std:   %STD%  ^(nur alte Kopien loeschen^)
echo.

set "TMPD=%TEMP%\ifc_import_paket"
if exist "%TMPD%" rmdir /s /q "%TMPD%"
mkdir "%TMPD%"
tar -xf "%PAKET%" -C "%TMPD%"
if errorlevel 1 (
    echo Entpacken fehlgeschlagen ^(tar.exe gibt es ab Windows 10 1803^).
    pause
    exit /b 1
)
if not exist "%TMPD%\PythonPartsScripts\IfcImport\__init__.py" (
    echo Paket unvollstaendig: PythonPartsScripts\IfcImport\__init__.py fehlt.
    pause
    exit /b 1
)

if defined STD (
    for %%O in (Library PythonPartsScripts PythonPartsActionbar) do (
        if exist "%STD%\%%O\IfcImport" (
            rmdir /s /q "%STD%\%%O\IfcImport"
            echo   geloescht: %STD%\%%O\IfcImport
        )
    )
)

set "FEHLT="
for %%O in (Library PythonPartsScripts PythonPartsActionbar) do (
    if exist "%USR%\%%O\IfcImport" rmdir /s /q "%USR%\%%O\IfcImport"
    robocopy "%TMPD%\%%O\IfcImport" "%USR%\%%O\IfcImport" /E /NFL /NDL /NJH /NJS /NP >nul
    rem robocopy: Rueckgabe ab 8 heisst, mindestens eine Datei kam nicht an.
    if errorlevel 8 (
        set "FEHLT=1"
        echo   Achtung: Kopie unvollstaendig: %USR%\%%O\IfcImport
    ) else (
        echo   kopiert: %USR%\%%O\IfcImport
    )
)
rmdir /s /q "%TMPD%"
echo.
if not exist "%USR%\Library\IfcImport\IfcImport.pyp" (
    set "FEHLT=1"
    echo Achtung: Library\IfcImport\IfcImport.pyp fehlt im Ziel.
)
if not defined FEHLT echo Fertig. Allplan jetzt starten.
pause
