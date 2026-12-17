"""IFC-Import als PythonPart: Einstieg für Allplan.

Standard-PythonPart wie Allplans Beispiel IfcExportImport: die Palette zeigt
das Zielteilbild und einen Knopf; der Knopf öffnet den Windows-Dialog und
importiert die gewählten Dateien (importieren.py). Gebaut wird nichts, ESC
schließt die Palette.
"""
from __future__ import annotations

import os

from CreateElementResult import CreateElementResult

from .fehler import melden, mit_meldung

try:
    from .importieren import palette_auffrischen, starten
except Exception:
    melden()
    raise

IMPORTIEREN = 1000                              # EventId des Knopfs in der .pyp


def check_allplan_version(_build_ele, _version) -> bool:
    """Alle Versionen ab 2027 (laut install-config)"""
    return True


def create_preview(_build_ele, _doc) -> CreateElementResult:
    """Bild in der Bibliothek: IfcImport.png neben der .pyp"""
    try:
        import NemAll_Python_AllplanSettings as AllplanSettings
        from Utils import LibraryBitmapPreview
        for holen in ("GetUsrPath", "GetStdPath"):
            f = getattr(AllplanSettings.AllplanPaths, holen, None)
            if f is None:
                continue
            bild = os.path.join(f(), "Library", "IfcImport", "IfcImport.png")
            if os.path.isfile(bild):
                return CreateElementResult(LibraryBitmapPreview.create_library_bitmap_preview(bild))
    except Exception:
        pass
    return CreateElementResult()


@mit_meldung
def create_element(build_ele, _doc) -> CreateElementResult:
    """Palette aktuell halten; es entsteht kein Element"""
    palette_auffrischen(build_ele)
    return CreateElementResult()


@mit_meldung
def on_control_event(build_ele, event_id, doc):
    """Knopf „Wählen und importieren“"""
    if event_id == IMPORTIEREN:
        starten(build_ele, doc)
    return True
