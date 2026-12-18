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
from dataclasses import dataclass, field

import NemAll_Python_BaseElements as AllplanBaseEle
import NemAll_Python_IFW_ElementAdapter as AllplanEleAdapter

from BuildingElementTupleUtil import BuildingElementTupleUtil

from . import dateiwahl
from .fehler import meldung, spur_schreiben


# ------------------------------------------------------------------ Teilbilder
def geladene_nummern() -> list[int]:
    """Nummern der Teilbilder, die gerade geöffnet sind (aktiv, aktiv im Hintergrund, passiv)"""
    return [int(nummer) for nummer, _ in AllplanBaseEle.DrawingFileService().GetFileState()]


def teilbilder_merken() -> list[tuple[int, object]]:
    """Ladezustand aller geöffneten Teilbilder vor dem Import (ImportIFC schaltet die übrigen ab)"""
    try:
        return [(int(n), zustand) for n, zustand in AllplanBaseEle.DrawingFileService().GetFileState()]
    except Exception:                            # nie den Import verhindern
        return []


def teilbilder_herstellen(doc, vorher: list[tuple[int, object]], ziel: int) -> list[int]:
    """Teilbilder, die der Import abgeschaltet oder herabgestuft hat, wieder so laden wie vorher.
    Das Zielteilbild bleibt, wie Allplan es nach dem Import gesetzt hat. Ein anderes Teilbild,
    das vorher aktiv war, kommt aktiv in den Hintergrund (nur eines kann aktiv sein).
    Gibt die Nummern zurück, die sich nicht wieder laden ließen."""
    if not vorher:
        return []
    ladestand = AllplanBaseEle.DrawingFileLoadState
    dienst = AllplanBaseEle.DrawingFileService()
    try:
        jetzt = {int(n): zustand for n, zustand in dienst.GetFileState()}
    except Exception:
        jetzt = {}
    fehlgeschlagen = []
    for n, zustand in vorher:
        if n == ziel:
            continue
        soll = ladestand.ActiveBackground if zustand == ladestand.ActiveForeground else zustand
        if jetzt.get(n) == soll:
            continue
        try:
            dienst.LoadFile(doc, n, soll)
        except Exception:
            fehlgeschlagen.append(n)
    return fehlgeschlagen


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
def _eine_datei(doc, nummer: int, pfad: str, geschosse: bool):
    """Eine IFC importieren; die Elemente, die Allplan zurückgibt.
    geschosse: mit Bauwerksstruktur (Allplans Standard), sonst alles ohne Geschosse ins Teilbild"""
    dienst = AllplanBaseEle.ExportImportService()
    flags = getattr(AllplanBaseEle, "Ifc_ImportFlags", None)
    if flags is not None:
        art = flags.IfcImport_DefaultMode if geschosse else flags.IfcImport_NoBuildingStructure
        liste = dienst.ImportIFC(doc, nummer, pfad, "", art)
    else:                                       # ältere Fassung der Schnittstelle: nur drei Werte, keine Wahl
        liste = dienst.ImportIFC(doc, nummer, pfad)
    return list(liste) if liste is not None else []


# ------------------------------------------------------------------ nur neue Elemente
# ImportIFC gibt womöglich nicht nur die Elemente dieser Datei zurück, sondern auch frühere
# Importe im selben Teilbild (beim zweiten Import hingen die schon abgelegten wieder an der
# Maus, 18.12.2026). Darum zählt als „neu“ nur, was es vor dem Aufruf nicht gab:
#  1. Kennungen (GetModelElementUUID) aller Elemente vorher, über
#     ElementsSelectService.SelectAllElements(doc) (beides in Allplans 2027-Beispielen);
#  2. dazu alle Kennungen, die ImportIFC in dieser Allplan-Sitzung schon zurückgegeben hat –
#     falls die Abfrage IFC-Elemente nicht liefert oder scheitert. Nach einem Neustart von
#     Allplan ist dieser Speicher leer.
#     importlib.reload() führt das Modul im alten __dict__ neu aus: so bleibt der Speicher erhalten.
_SITZUNG: set[str] = globals().get("_SITZUNG", set())
_LEER_GUID = "00000000-0000-0000-0000-000000000000"


def kennung(ele) -> str | None:
    """Model-Element-UUID als Text; None, wenn es keine gibt"""
    try:
        k = str(ele.GetModelElementUUID()).strip("{}").lower()
    except Exception:
        return None
    return k if k and k != _LEER_GUID else None


def vorhandene_kennungen(doc) -> set[str] | None:
    """Kennungen aller Elemente im Dokument; None, wenn die Abfrage nicht geht"""
    try:
        alle = AllplanBaseEle.ElementsSelectService.SelectAllElements(doc)
    except Exception:
        return None
    aus = set()
    for ele in alle:
        k = kennung(ele)
        if k is not None:
            aus.add(k)
    return aus


def nur_neue(liste: list, vorher: set[str] | None) -> tuple[list, int, int, int]:
    """(neue Elemente, schon bekannt laut Abfrage, schon bekannt nur laut Sitzungsspeicher, ohne Kennung).
    Ohne Kennung zählt als neu. Der Sitzungsspeicher gilt nur, wenn die Abfrage nichts
    Zurückgegebenes kannte – dann liefert sie die IFC-Elemente wohl nicht (oder ging nicht)."""
    kennungen = [kennung(ele) for ele in liste]
    abfrage = vorher or set()
    alt_abfrage = sum(1 for k in kennungen if k is not None and k in abfrage)
    bekannt = abfrage if alt_abfrage else abfrage | _SITZUNG
    neu, alt_sitzung, ohne = [], 0, 0
    gesehen = set()
    for ele, k in zip(liste, kennungen):
        if k is None:
            ohne += 1
            neu.append(ele)
        elif k in abfrage:
            pass                                # schon gezählt
        elif k in bekannt:
            alt_sitzung += 1
        elif k not in gesehen:                  # doppelt in derselben Liste: einmal genügt
            gesehen.add(k)
            neu.append(ele)
    _SITZUNG.update(k for k in kennungen if k is not None)
    return neu, alt_abfrage, alt_sitzung, ohne


def zahl(n: int) -> str:
    return f"{n:,}".replace(",", ".")


GEO_MERKMALE = (b"IFCMAPCONVERSION", b"IFCPROJECTEDCRS")
GEO_LESEN = 8 * 1024 * 1024          # die Georeferenz steht vorn bei Projekt und Kontext; große Dateien nicht ganz lesen


def georeferenziert(pfad: str) -> bool:
    """Hat die IFC eine Georeferenz (IfcMapConversion/IfcProjectedCRS)? Bei Lesefehlern: nein"""
    try:
        with open(pfad, "rb") as f:
            kopf = f.read(GEO_LESEN).upper()
        return any(m in kopf for m in GEO_MERKMALE)
    except OSError:
        return False


@dataclass
class Datei:
    """Eine importierte Datei: ihre neuen Elemente, einzeln abzulegen"""
    name: str
    elemente: list
    georef: bool = False


@dataclass
class Ergebnis:
    """Was ein Durchgang importiert hat"""
    nummer: int
    geschosse: bool
    anzahl_dateien: int
    gut: list = field(default_factory=list)        # (Name, Anzahl)
    leer: list = field(default_factory=list)       # (Name, 0)
    schlecht: list = field(default_factory=list)   # Text
    dateien: list = field(default_factory=list)    # Datei je Datei mit neuen Elementen, in Wahlreihenfolge
    spur: list = field(default_factory=list)       # Diagnose: je Datei zurückgegeben / neu / schon bekannt
    nur_sitzung: bool = False                      # Abfrage vorher ging nicht: nur der Sitzungsspeicher trennt alt/neu

    @property
    def summe(self) -> int:
        return sum(n for _, n in self.gut)

    @property
    def georef(self) -> list:
        """Namen der Dateien mit Georeferenz"""
        return [d.name for d in self.dateien if d.georef]


def importieren(be, doc) -> Ergebnis | None:
    """Knopf in der Palette: Dateien wählen, dann eine nach der anderen importieren.
    None, wenn abgebrochen oder nichts zu tun war (dann ist schon alles gesagt)"""
    try:
        pfade = dateiwahl.waehlen()
    except dateiwahl.DialogFehler as f:
        meldung(str(f))
        return None
    if not pfade:
        return None                             # abgebrochen: nichts zu sagen

    nummer = int(be.Ziel.value)
    if nummer not in geladene_nummern():
        meldung(f"Teilbild {nummer} ist nicht mehr geöffnet.\n\n"
                "Bitte das Zielteilbild in der Palette neu wählen und noch einmal importieren.")
        return None

    erg = Ergebnis(nummer, bool(be.Geschosse.value), len(pfade))
    vorher = teilbilder_merken()
    for pfad in pfade:
        name = os.path.basename(pfad)
        vorher_da = vorhandene_kennungen(doc)
        try:
            zurueck = _eine_datei(doc, nummer, pfad, erg.geschosse)
        except Exception as f:
            erg.schlecht.append(f"{name}: {f}")
            continue
        elemente, alt_abfrage, alt_sitzung, ohne = nur_neue(zurueck, vorher_da)
        quelle = (f"Abfrage vorher: {zahl(len(vorher_da))} Kennungen" if vorher_da is not None
                  else "Abfrage vorher ging nicht")
        erg.nur_sitzung |= vorher_da is None or alt_sitzung > 0
        erg.spur.append(f"{name}: zurückgegeben {len(zurueck)}, davon neu {len(elemente)}, "
                        f"schon bekannt {alt_abfrage + alt_sitzung} (laut Abfrage {alt_abfrage}, "
                        f"nur laut Sitzung {alt_sitzung}), ohne Kennung {ohne} ({quelle})")
        if zurueck and not elemente:
            erg.schlecht.append(f"{name}: Allplan gab nur schon vorhandene Elemente zurück "
                                f"({zahl(len(zurueck))}), nichts Neues")
            continue
        (erg.gut if elemente else erg.leer).append((name, len(elemente)))
        if elemente:
            erg.dateien.append(Datei(name, elemente, georeferenziert(pfad)))
    nicht_geladen = teilbilder_herstellen(doc, vorher, nummer)
    if nicht_geladen:
        erg.schlecht.append("Teilbilder nicht wieder geladen: " + ", ".join(str(n) for n in nicht_geladen))
    be.Letzter.value = (f"{len(erg.gut)} von {len(pfade)} Dateien, {zahl(erg.summe)} Elemente"
                        .replace("|", "/"))
    spur_schreiben([f"Import in Teilbild {nummer}: {z}" for z in erg.spur])
    return erg


def berichten(erg: Ergebnis, ablage: str = ""):
    """Abschlussmeldung; ablage: Zeile(n), wo die Elemente liegen"""
    zeilen = [f"Ziel: Teilbild {teilbild_name(erg.nummer)}",
              "Geschosse: " + ("aufgeteilt" if erg.geschosse else "nicht aufgeteilt")]
    if ablage:
        zeilen.append(ablage)
    zeilen.append("")
    if erg.gut:
        zeilen.append(f"Importiert ({zahl(erg.summe)} Elemente):")
        zeilen += [f"  {name} – {zahl(n)}" for name, n in erg.gut]
    if erg.leer:
        zeilen += ["", "Keine Elemente angekommen:"] + [f"  {name}" for name, _ in erg.leer]
        zeilen.append("  Die Datei ist leer, oder Allplan hat den Import abgelehnt"
                      " (zum Beispiel, weil das Teilbild nicht leer ist).")
    if erg.schlecht:
        zeilen += ["", "Fehler:"] + [f"  {t}" for t in erg.schlecht]
    if erg.nur_sitzung:
        zeilen += ["", "Hinweis: Neue und schon vorhandene Elemente ließen sich nur über diese Allplan-Sitzung",
                   "trennen. Nach einem Neustart von Allplan können frühere Importe wieder mit an der Maus hängen."]
    if erg.spur:
        zeilen += ["", "Spur (auch in %TEMP%\\ifc_import_spur.txt):"] + [f"  {t}" for t in erg.spur]
    meldung("\n".join(zeilen))
