@echo off
rem IFC Import nach Allplan kopieren, ohne das Paket neu zu installieren. Einfach doppelklicken.
rem Ohne PowerShell (keine Ausfuehrungsrichtlinie noetig); entpackt wird mit tar.exe aus Windows.
rem
rem   ifc-nach-allplan.cmd        Usr (nur fuer dich): Paket IFC-Import.allep
rem   ifc-nach-allplan.cmd Std    Std (fuer das ganze Buero): Paket IFC-Import_Std.allep;
rem                               danach wird deine eigene Usr-Kopie entfernt (Std wird ohnehin zuerst geladen)
rem
rem Pakete: neben dieser Datei (python allep_bauen.py [--std]), sonst in ..\_output.
rem Pfade aus allplan-pfad.txt neben dieser Datei:
rem   Zeile 1  Usr-Ordner, z. B.  \\server\allplan_daten_2027\Usr\kuerzel
rem   Zeile 2  Std-Ordner, z. B.  \\server\allplan_daten_2027\Std   (fuer Std noetig, sonst nur zur Pruefung)
rem Fehlt die Datei, fragt das Skript nach dem Usr-Ordner und legt sie an.
rem Ohne "Std" wird Std NIE veraendert: Ist IFC Import dort installiert, bricht das Skript ab.
rem Angefasst werden nur die drei Ordner IfcImport (Library, PythonPartsScripts, PythonPartsActionbar).
rem Std bricht ab, solange IFC Import in Usr als Plugin angemeldet ist (AllepPlugins\<UUID>.npd).
rem Allplan bitte vorher schliessen und danach neu starten.

setlocal EnableDelayedExpansion
set "HIER=%~dp0"
set "PFADE=%HIER%allplan-pfad.txt"
set "MODUS=Usr"
if /i "%~1"=="Std" set "MODUS=Std"
set "PAKETNAME=IFC-Import.allep"
if "%MODUS%"=="Std" set "PAKETNAME=IFC-Import_Std.allep"
set "PAKET=%HIER%%PAKETNAME%"
if not exist "%PAKET%" set "PAKET=%HIER%..\_output\%PAKETNAME%"
if not exist "%PAKET%" (
    echo Kein Paket gefunden: %PAKETNAME% fehlt neben dieser Datei und in _output.
    echo Erst bauen: python -I -B allep_bauen.py  ^(fuer Std: --std^)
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
if "%MODUS%"=="Std" if not defined STD (
    echo Fuer Std fehlt der Std-Ordner in Zeile 2 von allplan-pfad.txt.
    pause
    exit /b 1
)

if "%MODUS%"=="Std" (
    set "ZIEL=%STD%"
) else (
    set "ZIEL=%USR%"
    rem Ist IFC Import im Buero-Standard installiert, wuerde eine Usr-Kopie nie geladen - Std nicht anfassen.
    if defined STD if exist "%STD%\PythonPartsScripts\IfcImport\" (
        echo IFC Import ist in Std installiert ^(fuer das ganze Buero^):
        echo   %STD%
        echo Eine Kopie in Usr wuerde nie geladen. Std aktualisieren: ifc-nach-allplan.cmd Std
        pause
        exit /b 1
    )
)
if not exist "%ZIEL%\" (
    echo Ordner nicht erreichbar: %ZIEL%
    echo Pfad in allplan-pfad.txt pruefen.
    pause
    exit /b 1
)

rem Std: Ist IFC Import noch per Paket in deinem Usr angemeldet (Plugin-Manager), darf die Usr-Kopie
rem nicht geloescht werden - die Anmeldung zeigte sonst ins Leere: Fehler beim Start, und das Deinstallieren
rem im Plugin-Manager laesst Allplan abstuerzen. Erst deinstallieren, dann das Std-Paket installieren.
set "NPD=%USR%\PythonPartsActionbar\AllepPlugins\a6472d97a94e4f62a9ddaa31e45320ca.npd"
if "%MODUS%"=="Std" if exist "%NPD%" (
    echo IFC Import ist in deinem Usr als Plugin angemeldet:
    echo   %NPD%
    echo Abgebrochen, nichts geaendert. Erst in Allplan im Plugin-Manager IFC Import deinstallieren,
    echo dann IFC-Import_Std.allep ins Allplan-Fenster ziehen ^(installiert und meldet in Std an^).
    echo Stuerzt das Deinstallieren ab, weil die Usr-Dateien schon fehlen: Allplan schliessen und
    echo die oben genannte .npd-Datei von Hand loeschen.
    pause
    exit /b 1
)

echo IFC Import nach Allplan ^(%MODUS%^)
echo Paket: %PAKET%
echo Ziel:  %ZIEL%
if "%MODUS%"=="Std" echo Achtung: Std gilt fuer das ganze Buero.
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

set "FEHLT="
for %%O in (Library PythonPartsScripts PythonPartsActionbar) do (
    if exist "%ZIEL%\%%O\IfcImport" rmdir /s /q "%ZIEL%\%%O\IfcImport"
    robocopy "%TMPD%\%%O\IfcImport" "%ZIEL%\%%O\IfcImport" /E /NFL /NDL /NJH /NJS /NP >nul
    rem robocopy: Rueckgabe ab 8 heisst, mindestens eine Datei kam nicht an.
    if errorlevel 8 (
        set "FEHLT=1"
        echo   Achtung: Kopie unvollstaendig: %ZIEL%\%%O\IfcImport
    ) else (
        echo   kopiert: %ZIEL%\%%O\IfcImport
    )
)
rmdir /s /q "%TMPD%"

if "%MODUS%"=="Std" if not defined FEHLT (
    rem Eigene Usr-Kopie entfernen: Std wird zuerst geladen, die Usr-Kopie waere nur ein veralteter Rest.
    for %%O in (Library PythonPartsScripts PythonPartsActionbar) do (
        if exist "%USR%\%%O\IfcImport" (
            rmdir /s /q "%USR%\%%O\IfcImport"
            echo   entfernt ^(eigene Usr-Kopie^): %USR%\%%O\IfcImport
        )
    )
)
echo.
if not exist "%ZIEL%\Library\IfcImport\IfcImport.pyp" (
    set "FEHLT=1"
    echo Achtung: Library\IfcImport\IfcImport.pyp fehlt im Ziel.
)
if not defined FEHLT echo Fertig. Allplan jetzt starten.
pause
