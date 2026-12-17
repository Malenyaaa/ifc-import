"""IFC-Import als PythonPart: Einstieg für Allplan.

Interaktor nach dem Muster von Allplans Beispiel InteractorExamples/GeneralModification/
CopyElements (2027, nur Palette und Punkteingabe, kopiert wird nichts): Die Palette zeigt Zielteilbild, Haken und einen Knopf. Der Knopf öffnet den
Windows-Dialog und importiert die gewählten Dateien (importieren.py). Ist „Am
Mauspunkt ablegen“ an, hängen die importierten Elemente danach als Vorschau am
Mauszeiger, ein Klick legt sie ab (ablage.py), ESC lässt sie an der Lage aus der
Datei. ESC ohne laufende Ablage schließt die Palette.
"""
from __future__ import annotations

import os
from typing import Any

import NemAll_Python_IFW_Input as AllplanIFW

from BaseInteractor import BaseInteractor
from BuildingElementListService import BuildingElementListService
from BuildingElementPaletteService import BuildingElementPaletteService
from CreateElementResult import CreateElementResult

from .fehler import frage, melden, meldung, mit_meldung

try:
    from .ablage import Ablage
    from .importieren import berichten, importieren, palette_auffrischen
except Exception:
    melden()
    raise

IMPORTIEREN = 1000                              # EventId des Knopfs in der .pyp
LEERLAUF = "IFC-Dateien über die Palette importieren"
ABLAGE = "Ablagepunkt (ESC = Lage aus der Datei)"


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


def create_interactor(coord_input, _pyp_path, _global_str_table_service, build_ele_list,
                      build_ele_composite, control_props_list, _modify_uuid_list):
    """Interaktor anlegen.

    Ohne Hülle (@mit_meldung): Das Framework zählt die Parameter dieser Funktion
    (inspect.getfullargspec; 3, 7 oder sonst 8). Eine Hülle mit *args hat 0 und
    bekäme die 8er-Fassung – TypeError, 17.12.2026 in Allplan gesehen."""
    try:
        return IfcImport(coord_input, build_ele_list, build_ele_composite, control_props_list)
    except Exception:
        melden()
        raise


class IfcImport(BaseInteractor):
    """Palette, Import und Ablage am Mauspunkt"""

    @mit_meldung
    def __init__(self, coord_input, build_ele_list, build_ele_composite, control_props_list):
        self.coord_input = coord_input
        self.build_ele_list = build_ele_list
        self.build_ele = build_ele_list[0]
        self.ablage: Ablage | None = None
        self.ergebnis = None
        self.punkt = None
        palette_auffrischen(self.build_ele)
        self.palette_service = BuildingElementPaletteService(build_ele_list, build_ele_composite,
                                                             self.build_ele.script_name,
                                                             control_props_list, self.build_ele.pyp_file_name)
        self.palette_service.show_palette(self.build_ele.pyp_file_name)
        self._leerlauf()

    # ------------------------------------------------------------ Zustände
    def _leerlauf(self):
        """Keine Ablage: Klicks in der Zeichnung tun nichts"""
        self.ablage = None
        self.ergebnis = None
        self.punkt = None
        self.coord_input.InitFirstPointInput(AllplanIFW.InputStringConvert(LEERLAUF))

    def _ablage_beginnen(self, erg):
        try:
            self.ablage = Ablage(erg.elemente)
        except Exception as f:
            berichten(erg, f"Lage: aus der Datei (Ablegen ging nicht: {f})")
            self._leerlauf()
            return
        if not self._trotz_koordinaten_ablegen(erg):
            berichten(erg, "Lage: aus der Datei (echte Koordinaten behalten)")
            self._leerlauf()
            return
        self.ergebnis = erg
        self.punkt = None
        self.coord_input.InitFirstPointInput(AllplanIFW.InputStringConvert(ABLAGE))

    def _trotz_koordinaten_ablegen(self, erg) -> bool:
        """Kleine Warnung: IFC mit Georeferenz oder weit vom Nullpunkt soll meist an ihren Koordinaten bleiben"""
        gruende = []
        if erg.georef:
            gruende.append("Georeferenz in: " + ", ".join(erg.georef))
        if self.ablage.weit_weg():
            gruende.append("Lage mehr als 10 km vom Nullpunkt (vermutlich Landeskoordinaten)")
        if not gruende:
            return True
        return frage("Die IFC hat wahrscheinlich echte Koordinaten:\n  " + "\n  ".join(gruende)
                     + "\n\nBeim Ablegen am Mauspunkt bleibt sie nicht an diesen Koordinaten.\n"
                       "Trotzdem am Mauspunkt ablegen?\n\n"
                       "Ja = ablegen    Nein = an den Koordinaten lassen")

    def _ablage_beenden(self, zeile: str):
        erg = self.ergebnis
        self._leerlauf()
        self.palette_service.update_palette(-1, True)
        if erg is not None:
            berichten(erg, zeile)

    # ------------------------------------------------------------ Palette
    @mit_meldung
    def modify_element_property(self, page: int, name: str, value: Any):
        if self.palette_service.modify_element_property(page, name, value):
            self.palette_service.update_palette(-1, False)

    @mit_meldung
    def on_control_event(self, event_id: int):
        if event_id != IMPORTIEREN:
            return
        if self.ablage is not None:
            meldung("Erst ablegen (Klick in die Zeichnung) oder mit ESC an der Lage aus der Datei lassen.")
            return
        palette_auffrischen(self.build_ele)
        doc = self.coord_input.GetInputViewDocument()
        erg = importieren(self.build_ele, doc)
        self.palette_service.update_palette(-1, True)
        if erg is None:
            return
        if self.build_ele.Ablegen.value and erg.elemente:
            self._ablage_beginnen(erg)
        else:
            berichten(erg, "Lage: aus der Datei")

    # ------------------------------------------------------------ Zeichnung
    @mit_meldung
    def process_mouse_msg(self, mouse_msg: int, pnt, msg_info) -> bool:
        if self.ablage is None:
            return True
        punkt = self.coord_input.GetInputPoint(mouse_msg, pnt, msg_info).GetPoint()
        self.punkt = punkt
        doc = self.coord_input.GetInputViewDocument()
        if self.coord_input.IsMouseMove(mouse_msg):
            self.ablage.zeichnen(doc, punkt)
            return True
        gelungen, zeile = self.ablage.ablegen(doc, punkt, self.coord_input.GetViewWorldProjection())
        spur = self.ablage.spur
        self._ablage_beenden("\n".join([zeile, ""] + spur) if spur else zeile)
        return True

    @mit_meldung
    def on_preview_draw(self):
        if self.ablage is not None:
            self.ablage.zeichnen(self.coord_input.GetInputViewDocument(), self.punkt)

    def on_mouse_leave(self):
        self.on_preview_draw()

    def on_value_input_control_enter(self) -> bool:
        return True

    @mit_meldung
    def on_cancel_function(self) -> bool:
        """ESC: laufende Ablage beenden (Lage aus der Datei), sonst Palette schließen"""
        if self.ablage is not None:
            self._ablage_beenden("Lage: aus der Datei (Ablegen mit ESC beendet)")
            return False
        self.palette_service.close_palette()
        return True

    # ------------------------------------------------------------ Favoriten (wie im Allplan-Beispiel)
    def reset_param_values(self, _build_ele_list):
        BuildingElementListService.reset_param_values(self.build_ele_list)
        self.palette_service.update_palette(-1, True)

    def execute_save_favorite(self, file_name: str):
        BuildingElementListService.write_to_file(file_name, self.build_ele_list)

    def execute_load_favorite(self, file_name: str):
        BuildingElementListService.read_from_file(file_name, self.build_ele_list)
        self.palette_service.update_palette(-1, True)

    def __del__(self):
        try:
            BuildingElementListService.write_to_default_favorite_file(self.build_ele_list)
        except Exception:
            pass
