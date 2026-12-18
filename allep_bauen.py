"""Baut das Allplan-Plugin-Paket IFC-Import (.allep) aus den Quellen in diesem Ordner.

Aufruf:  python -I -B allep_bauen.py             schreibt <Name>.allep neben dieses Skript (Ziel Usr)
         python -I -B allep_bauen.py --std       schreibt <Name>_Std.allep (Ziel Std, fürs ganze Büro)
         python -I -B allep_bauen.py --pruefen    prüft nur, schreibt nichts

Usr: nur für den, der installiert; keine Adminrechte nötig. Std: für alle im Büro; laut Allplan
können in einer Arbeitsgruppe nur Benutzer mit Administratorrechten ein Std-Plugin installieren.
Beide Pakete haben dieselbe UUID (dasselbe Plugin) – vor dem Std-Paket das Usr-Paket deinstallieren.

Das Paket ist ein ZIP mit install-config.yml und den Ordnern, wie sie in Allplans Usr liegen
(Library, PythonPartsScripts, PythonPartsActionbar); Ziel ist USR, also ohne Adminrechte.
Die .pyp wird hier erzeugt (Name und Palette an einer Stelle). Symbole: symbole_aus_bild.ps1.

Umbenennen: nur NAME ändern. UUID nie ändern – gleiche UUID heißt beim Installieren „Update“.
"""
import re
import struct
import sys
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

HIER = Path(__file__).resolve().parent

NAME = {"de": "IFC Import", "en": "IFC Import"}    # Anzeigename (Werkzeug und Bereich der Actionbar)
UUID = "a6472d97-a94e-4f62-a9dd-aa31e45320ca"      # einmal erzeugt, nie ändern
VERSION = "1.3.3"                                 # 1.1: Haken „Geschosse aufteilen“, 1.2: am Mauspunkt ablegen, 1.2.1–1.2.3: Ablegen ohne Löschen (zwei 180°-Drehungen, Winkel in Grad), 1.3: Warnung bei echten Koordinaten, 1.3.1: übrige Teilbilder nach dem Import wieder geladen, 1.3.2: „Anderes Teilbild wählen“ aufgeklappt, 1.3.3: nur neue Elemente an der Maus, mehrere Dateien einzeln ablegen
PYP_VERSION = "1.3"
DEVELOPER = "Malenya"
TEIL = "IfcImport"                                # Ordner, .pyp, Symbole: alles heißt so
STD = "--std" in sys.argv[1:]
ZIELORT = "STD" if STD else "USR"                 # target-location im Paket
DATEI = re.sub(r"[^A-Za-z0-9_-]+", "-", NAME["de"]).strip("-") + ("_Std" if STD else "") + ".allep"


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def pyp():
    titel = esc(NAME["de"])
    return f"""<?xml version="1.0" encoding="utf-8"?>
<Element>
<Script><Name>{TEIL}.py</Name><Title>{titel}</Title><Version>{PYP_VERSION}</Version><Interactor>True</Interactor><ReadLastInput>True</ReadLastInput></Script>
<Constants>
<Constant><Name>IMPORTIEREN</Name><Value>1000</Value><ValueType>Integer</ValueType></Constant>
</Constants>
<Page><Name>{TEIL}</Name><Text>{titel}</Text><Parameters>
<Parameter><Name>ZielZeile</Name><Text>Importieren in</Text><Value> </Value><ValueTextDyn>ZielText</ValueTextDyn><ValueType>Text</ValueType></Parameter>
<Parameter><Name>KnopfZeile</Name><Text>IFC-Dateien</Text><ValueType>Row</ValueType><Parameters>
<Parameter><Name>Knopf</Name><Text>Wählen und importieren …</Text><EventId>1000</EventId><ValueType>Button</ValueType></Parameter>
</Parameters></Parameter>
<Parameter><Name>Geschosse</Name><Text>Geschosse aufteilen</Text><Value>False</Value><ValueType>CheckBox</ValueType></Parameter>
<Parameter><Name>Ablegen</Name><Text>Am Mauspunkt ablegen</Text><Value>True</Value><ValueType>CheckBox</ValueType></Parameter>
<Parameter><Name>LetzterZeile</Name><Text>Zuletzt</Text><Value> </Value><ValueTextDyn>Letzter</ValueTextDyn><ValueType>Text</ValueType><Visible>Letzter != ""</Visible></Parameter>
<Parameter><Name>TeilbildExpander</Name><Text>Anderes Teilbild wählen</Text><Value>False</Value><ValueType>Expander</ValueType><Parameters>
<Parameter><Name>Ziel</Name><Text>Teilbild</Text><Value>0</Value><ValueType>RadioButtonGroup</ValueType><Parameters>
<Parameter><Name>ZielListe</Name><Text>Teilbild</Text><Value>[_]</Value><ValueType>namedtuple(DisplayText,RadioButton)</ValueType><NamedTuple><TypeName>ZielListe</TypeName><FieldNames>Name,Nummer</FieldNames></NamedTuple></Parameter>
</Parameters></Parameter>
</Parameters></Parameter>
</Parameters></Page>
<Page><Name>__HiddenPage__</Name><Text></Text><Parameters>
<Parameter><Name>ZielText</Name><Text></Text><Value></Value><ValueType>String</ValueType></Parameter>
<Parameter><Name>Letzter</Name><Text></Text><Value></Value><ValueType>String</ValueType></Parameter>
</Parameters></Page>
</Element>
"""


def config():
    w = "\\"
    return "\r\n".join([
        "plugin:",
        f"  name: '{NAME['en']}'",
        f"  UUID: {UUID}",
        f"  version: {VERSION}",
        f"  developer: {DEVELOPER}",
        "  default-language: de",
        "  min-allplan-version: 2027",
        "",
        "installation:",
        f"  target-location: {ZIELORT}",
        "",
        "tools:",
        f"  - id: {TEIL}",
        f"    pyp: Library{w}{TEIL}{w}{TEIL}.pyp",
        "    display-name:",
        f"      de: '{NAME['de']}'",
        f"      en: '{NAME['en']}'",
        "    icons:",
        f"      small: PythonPartsActionbar{w}{TEIL}{w}{TEIL}_24.png",
        f"      large: PythonPartsActionbar{w}{TEIL}{w}{TEIL}_128.png",
        "",
        "task-area:",
        "  display-name:",
        f"    de: '{NAME['de']}'",
        f"    en: '{NAME['en']}'",
        "  layout:",
        f"    - {TEIL}",
        "",
    ])


class Fehler(Exception):
    pass


def png_groesse(daten):
    if daten[:8] != b"\x89PNG\r\n\x1a\n":
        raise Fehler("kein PNG")
    return struct.unpack(">II", daten[16:24])


def pruefen(text_pyp, inhalt):
    """Die Fallen, die Allplan 2027 still abstürzen lassen, und die Verweise"""
    if "xs:schema" in text_pyp:
        raise Fehler(".pyp: xs:schema-Rahmen (PythonPart startet in 2027 nicht)")
    wurzel = ET.fromstring(text_pyp.encode("utf-8"))
    for v in wurzel.iter("Value"):
        if v.text and "|" in v.text:
            raise Fehler(".pyp: '|' in <Value> (Allplan stürzt ab)")
    for t in wurzel.iter("Text"):
        if t.text and len(t.text) > 30:
            raise Fehler(f".pyp: Beschriftung länger als 30 Zeichen: {t.text!r}")
    if f"PythonPartsScripts/{TEIL}/__init__.py" not in inhalt:
        raise Fehler("Skriptpaket fehlt")
    for n, q in inhalt.items():
        if n.endswith(".png"):
            if n.startswith("PythonPartsActionbar"):
                g = int(re.search(r"_(\d+)(?:_dark)?\.png$", n).group(1))
                if png_groesse(q.read_bytes()) != (g, g):
                    raise Fehler(f"{n} ist nicht {g} x {g}")
            continue
        text = q.read_text(encoding="utf-8")
        if re.search(r"\b[A-Za-z]:[\\/]|\\\\[A-Za-z0-9_.-]+\\", text):
            raise Fehler(f"{n}: enthält einen Laufwerks- oder Netzpfad")


def sammeln():
    inhalt = {}
    skripte = HIER / "PythonPartsScripts" / TEIL
    for q in sorted(skripte.rglob("*")):
        if q.is_file() and "__pycache__" not in q.parts and q.suffix not in (".pyc", ".pyo"):
            inhalt[f"PythonPartsScripts/{TEIL}/{q.relative_to(skripte).as_posix()}"] = q
    sym = HIER / "symbole"
    for g in (24, 128):
        for suf in ("", "_dark"):
            q = sym / f"{TEIL}_{g}{suf}.png"
            if q.is_file():
                inhalt[f"PythonPartsActionbar/{TEIL}/{q.name}"] = q
            elif not suf:
                raise Fehler(f"fehlt: symbole/{q.name} (symbole_aus_bild.ps1 laufen lassen)")
    kachel = sym / f"{TEIL}_kachel.png"
    if not kachel.is_file():
        raise Fehler(f"fehlt: symbole/{kachel.name}")
    inhalt[f"Library/{TEIL}/{TEIL}.png"] = kachel
    return inhalt


DATUM = (2026, 1, 1, 0, 0, 0)


def schreiben(inhalt, text_pyp, text_cfg):
    eintraege = {"install-config.yml": text_cfg.encode("utf-8"),
                 f"Library/{TEIL}/{TEIL}.pyp": text_pyp.encode("utf-8")}
    for n, q in inhalt.items():
        eintraege[n] = q.read_bytes()
    ordner = set()
    for n in eintraege:
        teile = n.split("/")[:-1]
        for i in range(1, len(teile) + 1):
            ordner.add("/".join(teile[:i]) + "/")
    ziel = HIER / DATEI
    tmp = ziel.with_name(ziel.name + ".tmp")
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as z:
        for n in sorted(list(ordner) + list(eintraege), key=lambda n: n.rstrip("/").lower().split("/")):
            zi = zipfile.ZipInfo(n, DATUM)
            if n.endswith("/"):
                zi.external_attr = (0o40777 << 16) | 0x10
                z.writestr(zi, b"")
            else:
                zi.compress_type = zipfile.ZIP_DEFLATED
                zi.external_attr = 0o100666 << 16
                z.writestr(zi, eintraege[n])
    tmp.replace(ziel)
    return ziel


def main():
    try:
        text_pyp = pyp()
        inhalt = sammeln()
        pruefen(text_pyp, inhalt)
        text_cfg = config()
    except Fehler as e:
        print("FEHLER:", e)
        return 1
    print(text_cfg)
    print(f"{len(inhalt) + 2} Dateien")
    if "--pruefen" in sys.argv[1:]:
        return 0
    ziel = schreiben(inhalt, text_pyp, text_cfg)
    print(f"geschrieben: {ziel.name} ({ziel.stat().st_size} Bytes)")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
