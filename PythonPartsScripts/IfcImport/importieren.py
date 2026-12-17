"""IFC-Dateien in ein gewähltes Teilbild importieren, ohne Allplans Importdialog.

Allplans Import verlangt leere Zielteilbilder und verteilt die Geschosse der IFC
auf eigene Teilbilder. Hier geht alles in das Teilbild, das in der Palette
gewählt ist (vorgegeben: das aktive), und ohne Bauwerksstruktur
(Ifc_ImportFlags.IfcImport_NoBuildingStructure, wie im Allplan-Beispiel
BasisExamples/ExportImport/IfcExportImport für 2027). Mit dem Haken
„Geschosse aufteilen“ gilt Allplans Standard (IfcImport_DefaultMode).
"""
from __future__ import annotations

import os

import NemAll_Python_BaseElements as AllplanBaseEle
import NemAll_Python_IFW_ElementAdapter as AllplanEleAdapter

from BuildingElementTupleUtil import BuildingElementTupleUtil

from . import dateiwahl
from .fehler import meldung


# ------------------------------------------------------------------ Teilbilder
def geladene_nummern() -> list[int]:
    """Nummern der Teilbilder, die gerade geöffnet sind (aktiv, aktiv im Hintergrund, passiv)"""
    return [int(nummer) for nummer, _ in AllplanBaseEle.DrawingFileService().GetFileState()]


def aktive_nummer() -> int:
    return int(AllplanBaseEle.DrawingFileService.GetActiveFileNumber())


def teilbild_name(nummer: int) -> str:
    """„12 – Name“; kein „|“ im Text, sonst stürzt Allplan beim Aufbau der Palette ab"""
    try:
        name = AllplanEleAdapter.DocumentNameService.GetDocumentNameByFileNumber(nummer, True, False, " – ")
    except Exception:
        name = f"Teilbild {nummer}"
    return str(name).replace("|", "/")


def palette_auffrischen(be):
    """Liste der Teilbilder neu aufbauen, wenn sich die geöffneten Teilbilder geändert haben"""
    nummern = geladene_nummern()
    alt = [getattr(eintrag, "Nummer", None) for eintrag in (be.ZielListe.value or [])]
    if nummern != alt:
        tupel = BuildingElementTupleUtil.create_namedtuple_from_definition(be.ZielListe)
        if tupel is not None:
            be.ZielListe.value = [tupel(teilbild_name(n), n) for n in nummern]
    if be.Ziel.value not in nummern:
        be.Ziel.value = aktive_nummer()
    be.ZielText.value = teilbild_name(be.Ziel.value)


# ------------------------------------------------------------------ Import
def _eine_datei(doc, nummer: int, pfad: str, geschosse: bool) -> int:
    """Eine IFC importieren; Anzahl der Elemente, die Allplan zurückgibt.
    geschosse: mit Bauwerksstruktur (Allplans Standard), sonst alles ohne Geschosse ins Teilbild"""
    dienst = AllplanBaseEle.ExportImportService()
    flags = getattr(AllplanBaseEle, "Ifc_ImportFlags", None)
    if flags is not None:
        art = flags.IfcImport_DefaultMode if geschosse else flags.IfcImport_NoBuildingStructure
        liste = dienst.ImportIFC(doc, nummer, pfad, "", art)
    else:                                       # ältere Fassung der Schnittstelle: nur drei Werte, keine Wahl
        liste = dienst.ImportIFC(doc, nummer, pfad)
    return sum(1 for _ in liste) if liste is not None else 0


def _zahl(n: int) -> str:
    return f"{n:,}".replace(",", ".")


def starten(be, doc):
    """Knopf in der Palette: Dateien wählen, dann eine nach der anderen importieren"""
    try:
        pfade = dateiwahl.waehlen()
    except dateiwahl.DialogFehler as f:
        meldung(str(f))
        return
    if not pfade:
        return                                  # abgebrochen: nichts zu sagen

    nummer = int(be.Ziel.value)
    if nummer not in geladene_nummern():
        meldung(f"Teilbild {nummer} ist nicht mehr geöffnet.\n\n"
                "Bitte das Zielteilbild in der Palette neu wählen und noch einmal importieren.")
        return

    geschosse = bool(be.Geschosse.value)
    gut, leer, schlecht = [], [], []
    for pfad in pfade:
        name = os.path.basename(pfad)
        try:
            n = _eine_datei(doc, nummer, pfad, geschosse)
        except Exception as f:
            schlecht.append(f"{name}: {f}")
            continue
        (gut if n else leer).append((name, n))

    summe = sum(n for _, n in gut)
    ziel = teilbild_name(nummer)
    be.Letzter.value = (f"{len(gut)} von {len(pfade)} Dateien, {_zahl(summe)} Elemente"
                        .replace("|", "/"))

    zeilen = [f"Ziel: Teilbild {ziel}", "Geschosse: " + ("aufgeteilt" if geschosse else "nicht aufgeteilt"), ""]
    if gut:
        zeilen.append(f"Importiert ({_zahl(summe)} Elemente):")
        zeilen += [f"  {name} – {_zahl(n)}" for name, n in gut]
    if leer:
        zeilen += ["", "Keine Elemente angekommen:"] + [f"  {name}" for name, _ in leer]
        zeilen.append("  Die Datei ist leer, oder Allplan hat den Import abgelehnt"
                      " (zum Beispiel, weil das Teilbild nicht leer ist).")
    if schlecht:
        zeilen += ["", "Fehler:"] + [f"  {t}" for t in schlecht]
    meldung("\n".join(zeilen))
