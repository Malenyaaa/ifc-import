"""Importierte Elemente am Mauspunkt ablegen: Vorschau und Verschieben.

ImportIFC legt die Elemente an die Lage aus der Datei. Danach hängen sie hier
als Vorschau am Mauszeiger: ein Kasten um alles (GetMinMaxBox), bei nicht zu
vielen Elementen dazu ihre Geometrie. Anfasspunkt ist die Ecke unten links des
Kastens im Grundriss. Verschoben wird nur in X und Y – die Höhen aus der IFC
bleiben, auch wenn der Punkt in einer anderen Höhe gepickt wird.

Verschoben wird über den Modellzugriff (GetElements, ElementTransform,
ModifyElements), nie durch Kopieren und Löschen – siehe ablegen().
"""
from __future__ import annotations

import NemAll_Python_AllplanSettings as AllplanSettings
import NemAll_Python_BaseElements as AllplanBaseEle
import NemAll_Python_BasisElements as AllplanBasisEle
import NemAll_Python_Geometry as AllplanGeo
import NemAll_Python_IFW_ElementAdapter as AllplanEleAdapter

GEOMETRIE_HOECHSTENS = 300       # mehr Elemente: nur der Kasten (Vorschau bleibt flüssig)


class Ablage:
    """Eine laufende Ablage: Elemente, Anfasspunkt, Vorschau"""

    def __init__(self, elemente: list):
        self.elemente = AllplanEleAdapter.BaseElementAdapterList(elemente)
        self.kasten = AllplanBaseEle.GetMinMaxBox(self.elemente)
        mi = self.kasten.Min
        self.anfass = AllplanGeo.Point3D(mi.X, mi.Y, mi.Z)
        self.vorschau = self._vorschau_bauen()

    # ------------------------------------------------------------ Vorschau
    def _vorschau_bauen(self) -> list:
        """Vorschau an der Lage aus der Datei; gezeichnet wird sie um den Abstand verschoben"""
        eig = AllplanSettings.AllplanGlobalSettings.GetCurrentCommonProperties()
        aus = []
        mi, ma = self.kasten.Min, self.kasten.Max
        unten = [(mi.X, mi.Y), (ma.X, mi.Y), (ma.X, ma.Y), (mi.X, ma.Y), (mi.X, mi.Y)]
        # Kasten aus einzelnen Linien; scheitert er, wird trotzdem abgelegt (Vorschau ist nur Hilfe)
        try:
            for z in (mi.Z, ma.Z):
                for (x1, y1), (x2, y2) in zip(unten, unten[1:]):
                    aus.append(AllplanBasisEle.ModelElement3D(
                        eig, AllplanGeo.Line3D(AllplanGeo.Point3D(x1, y1, z), AllplanGeo.Point3D(x2, y2, z))))
            for x, y in unten[:4]:
                aus.append(AllplanBasisEle.ModelElement3D(
                    eig, AllplanGeo.Line3D(AllplanGeo.Point3D(x, y, mi.Z), AllplanGeo.Point3D(x, y, ma.Z))))
        except Exception:
            aus = []
        if len(self.elemente) <= GEOMETRIE_HOECHSTENS:
            for ele in self.elemente:
                try:
                    geo = ele.GetModelGeometry()
                    if geo is not None:
                        aus.append(AllplanBasisEle.ModelElement3D(eig, geo))
                except Exception:
                    pass                    # Geometrie, die sich nicht zeigen lässt: dann eben nur im Kasten
        return aus

    def abstand(self, punkt: AllplanGeo.Point3D) -> AllplanGeo.Vector3D:
        """Verschiebung vom Anfasspunkt zum gepickten Punkt, nur X und Y"""
        return AllplanGeo.Vector3D(punkt.X - self.anfass.X, punkt.Y - self.anfass.Y, 0.0)

    def zeichnen(self, doc, punkt: AllplanGeo.Point3D | None):
        """Vorschau am Punkt; ohne Punkt (Maus außerhalb) an der Lage aus der Datei"""
        if not self.vorschau:
            return
        matrix = AllplanGeo.Matrix3D()
        if punkt is not None:
            matrix.SetTranslation(self.abstand(punkt))
        AllplanBaseEle.DrawElementPreview(doc, matrix, self.vorschau, False, None)

    # ------------------------------------------------------------ Verschieben
    def ablegen(self, doc, punkt: AllplanGeo.Point3D, _ansicht=None) -> tuple[bool, str]:
        """Elemente an den Punkt schieben, ohne etwas zu löschen. (gelungen, Zeile für die Meldung)

        Wie in Allplans Modellzugriff: GetElements holt die Elemente als Python-Objekte,
        ElementTransform verschiebt sie, ModifyElements schreibt sie an dieselbe Stelle der
        Datenbank zurück (gleiches Element, gleiche Kennung). Danach wird am Umriss geprüft,
        ob sie wirklich dort liegen.

        Bis 1.2.0 wurde kopiert und das Original gelöscht – in Allplan war danach nichts mehr
        da (17.12.2026). Darum hier nie DeleteElements."""
        v = self.abstand(punkt)
        if abs(v.X) < 1e-6 and abs(v.Y) < 1e-6:
            return True, "Lage: aus der Datei (Punkt = Anfasspunkt)"
        objekte = [o for o in (AllplanBaseEle.GetElements(self.elemente) or []) if o is not None]
        if not objekte:
            return False, ("Lage: aus der Datei – Allplan gibt diese Elemente nicht zum Verschieben heraus. "
                           "Bitte mit Allplans „Verschieben“ ablegen.")
        AllplanBaseEle.ElementTransform(v, 0.0, 0.0, 0.0, objekte)
        AllplanBaseEle.ModifyElements(doc, objekte)
        teil = "" if len(objekte) == len(self.elemente) else f" ({len(objekte)} von {len(self.elemente)} Elementen)"
        weg = f"um {v.X / 1000:.3f} m in X und {v.Y / 1000:.3f} m in Y".replace(".", ",")
        try:
            neu = AllplanBaseEle.GetMinMaxBox(self.elemente)
            soll_x, soll_y = self.kasten.Min.X + v.X, self.kasten.Min.Y + v.Y
            if abs(neu.Min.X - soll_x) < 1.0 and abs(neu.Min.Y - soll_y) < 1.0:
                return True, f"Abgelegt: {weg} verschoben{teil}"
            if abs(neu.Min.X - self.kasten.Min.X) < 1.0 and abs(neu.Min.Y - self.kasten.Min.Y) < 1.0:
                return False, (f"Lage: aus der Datei – Verschieben {weg} hat nicht gewirkt. "
                               "Bitte mit Allplans „Verschieben“ ablegen.")
        except Exception:
            pass
        return True, f"Verschoben {weg}{teil} – Lage nicht nachgeprüft, bitte ansehen"
