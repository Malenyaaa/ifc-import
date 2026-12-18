"""Python-Fehler als Allplan-Meldung zeigen statt nur im Trace-Fenster."""
from __future__ import annotations

import functools
import os
import sys
import tempfile
import traceback

import NemAll_Python_Utility as AllplanUtil

TITEL = "IFC-Import"
_gezeigt: set = set()          # jede Fehlerstelle nur einmal (create_element läuft oft)


def meldung(text: str):
    """Hinweis an den Nutzer; scheitert die Meldung selbst, bleibt nur das Trace-Fenster"""
    try:
        AllplanUtil.ShowMessageBox(f"{TITEL}\n\n{text}", AllplanUtil.MB_OK)
    except Exception:
        print(f"{TITEL}: {text}")


def frage(text: str) -> bool:
    """Ja/Nein an den Nutzer (Allplans MB_YESNO); scheitert die Frage, gilt Nein"""
    try:
        return AllplanUtil.ShowMessageBox(f"{TITEL}\n\n{text}", AllplanUtil.MB_YESNO) == AllplanUtil.IDYES
    except Exception:
        return False


def melden():
    """Den gerade behandelten Python-Fehler zeigen; voller Text in einer Datei im Temp-Ordner"""
    art, wert, tb = sys.exc_info()
    letzte = traceback.extract_tb(tb)[-1:] if tb else []
    schluessel = (art.__name__ if art else "", *((letzte[0].filename, letzte[0].lineno) if letzte else ()))
    if schluessel in _gezeigt:
        return
    _gezeigt.add(schluessel)
    try:
        datei = os.path.join(tempfile.gettempdir(), "ifc_import_fehler.txt")
        try:
            with open(datei, "w", encoding="utf-8") as f:
                f.write(traceback.format_exc())
        except Exception:
            datei = "(nicht geschrieben)"
        stellen = [f"{os.path.basename(s.filename)} Zeile {s.lineno}, {s.name}"
                   for s in traceback.extract_tb(tb)[-3:]]
        meldung(f"Python-Fehler – {art.__name__ if art else 'Fehler'}: {wert}\n\n"
                + "\n".join(stellen) + f"\n\nVoller Text: {datei}")
    except Exception:
        pass


SPUR_DATEI = "ifc_import_spur.txt"   # im Temp-Ordner; wächst je Import um ein paar Zeilen
SPUR_HOECHSTENS = 512 * 1024         # größer: neu anfangen


def spur_schreiben(zeilen: list[str]) -> str:
    """Diagnosezeilen mit Uhrzeit an %TEMP%\\ifc_import_spur.txt anhängen; der Pfad, oder "" wenn es nicht ging"""
    if not zeilen:
        return ""
    try:
        import datetime
        datei = os.path.join(tempfile.gettempdir(), SPUR_DATEI)
        art = "w" if os.path.isfile(datei) and os.path.getsize(datei) > SPUR_HOECHSTENS else "a"
        zeit = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with open(datei, art, encoding="utf-8") as f:
            f.writelines(f"{zeit}  {z}\n" for z in zeilen)
        return datei
    except Exception:
        return ""


def mit_meldung(funktion):
    """Fehler in der Funktion melden und weiterreichen"""

    @functools.wraps(funktion)
    def huelle(*args, **kwargs):
        try:
            return funktion(*args, **kwargs)
        except Exception:
            melden()
            raise

    return huelle
