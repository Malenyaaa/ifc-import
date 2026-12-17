"""Importierte Elemente am Mauspunkt ablegen: Vorschau und Verschieben.

ImportIFC legt die Elemente an die Lage aus der Datei. Danach hängen sie hier
als Vorschau am Mauszeiger: ein Kasten um alles (GetMinMaxBox), bei nicht zu
vielen Elementen dazu ihre Geometrie. Anfasspunkt ist die Ecke unten links des
Kastens im Grundriss. Verschoben wird nur in X und Y – die Höhen aus der IFC
bleiben, auch wenn der Punkt in einer anderen Höhe gepickt wird.

Verschoben wird mit zwei Drehungen um 180° (RotateElements), an Ort und Stelle,
nie durch Kopieren und Löschen – siehe ablegen().
"""
from __future__ import annotations

import math

import NemAll_Python_AllplanSettings as AllplanSettings
import NemAll_Python_BaseElements as AllplanBaseEle
import NemAll_Python_BasisElements as AllplanBasisEle
import NemAll_Python_Geometry as AllplanGeo
import NemAll_Python_IFW_ElementAdapter as AllplanEleAdapter

GEOMETRIE_HOECHSTENS = 300       # mehr Elemente: nur der Kasten (Vorschau bleibt flüssig)
WEIT_WEG = 10_000_000.0          # mm; Umriss mehr als 10 km vom Nullpunkt: vermutlich echte Koordinaten (UTM, GK)


class Ablage:
    """Eine laufende Ablage: Elemente, Anfasspunkt, Vorschau"""

    def __init__(self, elemente: list):
        self.elemente = AllplanEleAdapter.BaseElementAdapterList(elemente)
        self.spur: list[str] = []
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

    def weit_weg(self) -> bool:
        """Liegt der Umriss mehr als 10 km vom Nullpunkt? Dann sind es vermutlich Landeskoordinaten"""
        mi, ma = self.kasten.Min, self.kasten.Max
        return max(abs(mi.X), abs(mi.Y), abs(ma.X), abs(ma.Y)) > WEIT_WEG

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
    def _drehen(self, doc, ansicht, x: float, y: float):
        """Alle Elemente um 180° um (x, y) im Grundriss drehen – an Ort und Stelle, ohne Kopie"""
        # Winkel in GRAD: mit math.pi drehte Allplan 2027 um 3,14° (Spur vom 17.12.2026)
        pkt = AllplanGeo.Point2D(x, y)
        try:
            AllplanBaseEle.RotateElements(doc, self.elemente, pkt, 180.0, ansicht)
        except TypeError:                       # falls die Schnittstelle einen Winkel als Angle will
            AllplanBaseEle.RotateElements(doc, self.elemente, pkt, AllplanGeo.Angle(math.pi), ansicht)

    def _umriss(self) -> str:
        try:
            k = AllplanBaseEle.GetMinMaxBox(self.elemente)
            return f"({k.Min.X:.0f}/{k.Min.Y:.0f}/{k.Min.Z:.0f})–({k.Max.X:.0f}/{k.Max.Y:.0f}/{k.Max.Z:.0f})"
        except Exception as f:
            return f"Fehler {type(f).__name__}: {f}"

    def _arten(self) -> str:
        arten = {}
        for e in self.elemente:
            try:
                n = e.GetElementAdapterType().GetTypeName()
            except Exception as f:
                n = f"? {type(f).__name__}"
            arten[n] = arten.get(n, 0) + 1
        return ", ".join(f"{k} ×{v}" for k, v in arten.items())

    def _liegt(self, x: float, y: float) -> bool:
        """Liegt die Ecke unten links des Umrisses bei (x, y)? (1 mm Toleranz)"""
        k = AllplanBaseEle.GetMinMaxBox(self.elemente)
        return abs(k.Min.X - x) < 1.0 and abs(k.Min.Y - y) < 1.0

    def ablegen(self, doc, punkt: AllplanGeo.Point3D, ansicht) -> tuple[bool, str]:
        """Elemente an den Punkt schieben, ohne etwas zu löschen. (gelungen, Zeile für die Meldung)

        Die Schnittstelle hat kein Verschieben vorhandener Elemente, GetElements gibt
        IFC-Elemente nicht heraus (1.2.1, in Allplan gesehen). RotateElements ändert sie aber
        an Ort und Stelle: Zwei Drehungen um 180° um A und dann um B ergeben zusammen eine
        reine Verschiebung um 2·(B − A) – die Elemente stehen danach wieder gleich herum.
        Mit B = A + v/2 ist das genau v. Gedreht wird im Grundriss, die Höhen bleiben.
        Danach wird am Umriss geprüft; ist nur die erste Drehung angekommen, wird sie
        zurückgedreht.

        Bis 1.2.0 wurde kopiert und das Original gelöscht – in Allplan war danach nichts mehr
        da (17.12.2026). Darum hier nie DeleteElements."""
        v = self.abstand(punkt)
        if abs(v.X) < 1e-6 and abs(v.Y) < 1e-6:
            return True, "Lage: aus der Datei (Punkt = Anfasspunkt)"
        ax, ay = self.anfass.X, self.anfass.Y
        bx, by = ax + v.X / 2, ay + v.Y / 2
        weg = f"um {v.X / 1000:.3f} m in X und {v.Y / 1000:.3f} m in Y".replace(".", ",")
        mi, ma = self.kasten.Min, self.kasten.Max
        self.spur = [f"Spur – Elemente: {self._arten()}", f"Umriss vorher: {self._umriss()}",
                     f"Drehpunkte: A ({ax:.0f}/{ay:.0f}), B ({bx:.0f}/{by:.0f})"]
        for name, (x, y) in (("1", (ax, ay)), ("2", (bx, by))):
            try:
                self._drehen(doc, ansicht, x, y)
                self.spur.append(f"Drehung {name}: ok, Umriss {self._umriss()}")
            except Exception as f:
                self.spur.append(f"Drehung {name}: Fehler {type(f).__name__}: {f}")
        try:
            if self._liegt(mi.X + v.X, mi.Y + v.Y):
                self.spur = []                  # Spur nur, wenn etwas schiefging
                return True, f"Abgelegt: {weg} verschoben"
            if self._liegt(mi.X, mi.Y):
                return False, (f"Lage: aus der Datei – Verschieben {weg} hat nicht gewirkt. "
                               "Bitte mit Allplans „Verschieben“ ablegen.")
            if self._liegt(2 * ax - ma.X, 2 * ay - ma.Y):          # nur die erste Drehung kam an
                self._drehen(doc, ansicht, ax, ay)
                return False, ("Lage: aus der Datei – Verschieben ging nur halb und wurde zurückgedreht. "
                               "Bitte prüfen und mit Allplans „Verschieben“ ablegen.")
        except Exception as f:
            self.spur.append(f"Prüfung: Fehler {type(f).__name__}: {f}")
        return True, f"Verschoben {weg} – Lage nicht nachgeprüft, bitte ansehen"
