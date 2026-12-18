# IFC Import

Allplan-2027-Plugin: importiert IFC-Dateien **direkt in ein Teilbild** – vorgegeben ist das aktive –
**ohne Geschossaufteilung**. Man muss vorher weder ein leeres Teilbild suchen noch Teilbilder abwählen.

> Stand 1.3.3 (noch ungetestet: nur neue Elemente an der Maus und mehrere Dateien einzeln ablegen, dazu aus 1.3.x die Warnung bei echten Koordinaten und das Wiederladen der übrigen Teilbilder nach dem Import); bis 1.2.3 in Allplan 2027 getestet: Installation, Import ohne Geschosse, Import in ein Teilbild, in dem schon etwas liegt, Vorschau am Mauszeiger, Ablegen. Noch nicht geprüft: siehe „Offen“.
>
> Inoffiziell, nicht von der ALLPLAN GmbH und nicht von buildingSMART. Allplan ist eine Marke der ALLPLAN GmbH;
> IFC und das IFC-Logo sind eingetragene Marken der buildingSMART International Limited.

## Bedienung

1. Paket aus den [Releases](https://github.com/Malenyaaa/ifc-import/releases) in Allplan installieren: `IFC-Import.allep` landet in **Usr**, nur für dich, Adminrechte sind nicht nötig. `IFC-Import_Std.allep` landet im **Bürostandard (Std)** für alle. Laut Allplan können in einer Arbeitsgruppe nur Benutzer mit Administratorrechten ein Std-Plugin installieren. Beide sind dasselbe Plugin (gleiche UUID): Vor dem Std-Paket das Usr-Paket deinstallieren. In der Actionbar erscheint der Bereich „IFC Import“.
2. Werkzeug starten. In der Palette steht unter „Importieren in“ das Zielteilbild, unter „Anderes Teilbild wählen“ jedes geöffnete Teilbild.
3. „Wählen und importieren …“ öffnet den Windows-Dialog. Mehrere Dateien auf einmal sind möglich, der letzte Ordner wird gemerkt (`%APPDATA%\IfcImport\letzter_ordner.txt`).
4. Haken **„Geschosse aufteilen“** (Standard aus): an = mit Bauwerksstruktur wie Allplans Standard-Import; aus = alles ohne Geschosse ins gewählte Teilbild. Die Palette merkt sich die letzte Einstellung.
5. Haken **„Am Mauspunkt ablegen“** (Standard an): Nach dem Import hängt die IFC als Vorschau am Mauszeiger. Gezeigt wird ein Kasten um alles, bis 300 Elemente auch die Geometrie. Anfasspunkt ist die Ecke unten links im Grundriss. Ein Klick legt die IFC ab. Verschoben wird nur in X und Y, die Höhen aus der IFC bleiben. ESC lässt sie an der Lage aus der Datei. An der Maus hängt nur, was dieser Import neu angelegt hat, nicht frühere Importe im selben Teilbild. Mehrere Dateien auf einmal werden **einzeln** abgelegt, eine nach der anderen; die Statuszeile zeigt „Datei 2 von 3: name.ifc“. ESC lässt die gerade hängende und alle restlichen an der Lage aus der Datei, schon abgelegte bleiben liegen. **Warnung:** Hat die IFC wahrscheinlich echte Koordinaten (Georeferenz `IfcMapConversion`/`IfcProjectedCRS` in den ersten 8 MB, oder Umriss mehr als 10 km vom Nullpunkt), fragt das Plugin vorher. Bei Nein bleibt sie an ihren Koordinaten.
6. Danach meldet das Plugin je Datei die Anzahl der Elemente, dazu leere oder abgelehnte Dateien und Fehler.
7. ESC schließt die Palette. Gebaut wird nichts.

Bei einem Python-Fehler erscheint eine Meldung, der volle Text steht in `%TEMP%\ifc_import_fehler.txt`.

Jeder Import schreibt eine Spur in die Abschlussmeldung und nach `%TEMP%\ifc_import_spur.txt`: je Datei, wie viele Elemente Allplan zurückgegeben hat, wie viele davon neu und wie viele schon bekannt waren.

## Aktualisieren ohne Neuinstallation

`ifc-nach-allplan.cmd` auf dem Rechner mit Allplan doppelklicken (Allplan vorher schließen). Das aktualisiert Usr. Mit `ifc-nach-allplan.cmd Std` wird stattdessen der Bürostandard aktualisiert (Paket `IFC-Import_Std.allep`) und die eigene Usr-Kopie entfernt. Ist IFC Import noch per Paket in Usr angemeldet (Plugin-Manager), bricht `Std` ab, ohne etwas zu ändern: Sonst zeigte die Anmeldung auf gelöschte Dateien, Allplan meldet beim Start einen fehlenden Pfad, und das Deinstallieren lässt Allplan abstürzen. Dann erst im Plugin-Manager deinstallieren und `IFC-Import_Std.allep` installieren. Ohne `Std` wird Std nie verändert: Ist IFC Import dort installiert, bricht das Skript ab, weil eine Usr-Kopie nie geladen würde. Das Skript packt `IFC-Import.allep` aus (neben dem Skript, sonst `..\_output\`), mit `tar` aus Windows und ohne PowerShell. Dann ersetzt es die drei Ordner `IfcImport` in Allplans Usr (`Library`, `PythonPartsScripts`, `PythonPartsActionbar`).
Den Usr-Ordner liest es aus `allplan-pfad.txt` neben dem Skript. Fehlt die Datei, fragt es danach und legt sie an. Die zweite Zeile nennt den Std-Ordner. Für `Std` ist sie nötig, sonst dient sie nur der Prüfung, ob IFC Import in Std installiert ist. Allplan sucht Skripte zuerst in Std. Die Datei ist ignoriert und kommt nicht ins Repo.

## Paket bauen

```
python -I -B allep_bauen.py            # schreibt IFC-Import.allep (Usr)
python -I -B allep_bauen.py --std      # schreibt IFC-Import_Std.allep (Std, ganzes Büro)
python -I -B allep_bauen.py --pruefen  # prüft nur
powershell -ExecutionPolicy Bypass -File symbole_aus_bild.ps1 -Vorlage <bild>   # Symbole aus einer Bildvorlage
```

`allep_bauen.py` erzeugt die `.pyp` selbst und prüft, was Allplan 2027 still abstürzen lässt: `|` in einem Wert und einen `xs:schema`-Rahmen. Außerdem prüft es Beschriftungen über 30 Zeichen, Laufwerks- und Netzpfade sowie die Symbolgrößen.
Der Name steht nur in `NAME`. Die `UUID` darf sich nie ändern, denn gleiche UUID heißt beim Installieren „Update“.

## Test

`test/zwei_geschosse.ifc` (erzeugt von `test/test_ifc_erzeugen.py`): zwei Geschosse auf ±0,00 und +3,00 m, in jedem ein Quader 2,00 × 1,00 × 0,50 m (unten blau, oben türkis). Ohne Haken müssen beide Quader im gewählten Teilbild landen, mit Haken je Geschoss getrennt.

## Technik

- Standard-PythonPart nach Allplans Beispiel `BasisExamples/ExportImport/IfcExportImport` (2027).
- Import über `ExportImportService.ImportIFC(doc, teilbild, pfad, "", Ifc_ImportFlags.IfcImport_NoBuildingStructure)`. Fehlen die Flags (ältere Schnittstelle), wird mit drei Werten aufgerufen.
- Ablegen: Die Schnittstelle hat kein „Verschieben“, und `GetElements` gibt IFC-Elemente nicht heraus. `RotateElements` ändert sie aber an Ort und Stelle: Zwei Drehungen um 180° um A und B ergeben zusammen eine reine Verschiebung um 2·(B − A), die Elemente stehen danach wieder gleich herum. Gedreht wird im Grundriss, die Höhen bleiben. Danach prüft das Plugin am Umriss. Ist nur die erste Drehung angekommen, dreht es zurück. Der Winkel geht in **Grad** an `RotateElements` (mit π drehte Allplan 2027 um 3,14°). Geht etwas schief, zeigt die Meldung eine Spur (Elementarten, Umriss vor und nach jeder Drehung). Es wird **nie gelöscht**. Nur neue Elemente: Vor jedem `ImportIFC` merkt sich das Plugin die Kennungen (`GetModelElementUUID`) aller Elemente über `ElementsSelectService.SelectAllElements`; danach zählt nur, was neu ist. Kennt die Abfrage keines der zurückgegebenen Elemente (geht nicht oder liefert keine IFC-Elemente), trennt ein Sitzungsspeicher: alle Kennungen, die `ImportIFC` in dieser Allplan-Sitzung schon zurückgegeben hat. Der ist nach einem Neustart von Allplan leer – greift er, sagt es die Meldung. Bis 1.2.0 wurde kopiert und das Original gelöscht, danach war in Allplan nichts mehr da. Vorschau mit `GetMinMaxBox` und `DrawElementPreview`, Interaktor nach dem Beispiel `InteractorExamples/GeneralModification/CopyElements`.
- Dateidialog: `comdlg32.GetOpenFileNameW` über ctypes. Allplans Palettendialog nimmt nur eine Datei.

## Offen (noch nicht in Allplan geprüft)

- Gibt `ImportIFC` beim zweiten Import auch die früheren Elemente des Teilbilds zurück? Die Spur zeigt es („schon bekannt“ größer 0).
- Haken „Geschosse aufteilen“: Was macht Allplan damit, legt es neue Teilbilder je Geschoss an?
- Bleiben die IFC-Attribute nach dem Ablegen erhalten?
- Welche Importeinstellungen gelten (Attribute, Layer)?
- Geht ein passives Teilbild als Ziel?
- Ist die Vorschau bei großen Dateien flüssig?
- Wie sieht das Symbol in der Actionbar aus, hell und dunkel?

## Lizenz

MIT, siehe `LICENSE`.
