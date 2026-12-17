"""Schreibt test/zwei_geschosse.ifc: kleinste IFC4-Datei zum Prüfen des Plugins.

Inhalt: Projekt > Grundstück > Gebäude > zwei Geschosse („Geschoss 0“ auf ±0,00 und
„Geschoss 1“ auf +3,00 m), in jedem ein Quader 2,00 × 1,00 × 0,50 m (IfcBuildingElementProxy),
unten blau, oben türkis. Ohne Haken „Geschosse aufteilen“ müssen beide Quader im gewählten
Teilbild landen, mit Haken je Geschoss getrennt.

Aufruf: python -I -B test_ifc_erzeugen.py
"""
import uuid
from pathlib import Path

ZIEL = Path(__file__).resolve().parent / "zwei_geschosse.ifc"
ZEICHEN = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz_$"


def guid(name: str) -> str:
    """IFC-GlobalId (22 Zeichen), fest aus dem Namen abgeleitet: gleiche Datei bei jedem Lauf"""
    n = uuid.uuid5(uuid.NAMESPACE_URL, "ifc-import-test/" + name).int
    aus = ZEICHEN[n >> 126]
    for i in range(21):
        aus += ZEICHEN[(n >> (120 - 6 * i)) & 63]
    return aus


def main():
    z = []
    nr = [0]

    def e(text):
        nr[0] += 1
        z.append(f"#{nr[0]}={text};")
        return f"#{nr[0]}"

    person = e("IFCPERSON($,'Malenya',$,$,$,$,$,$)")
    org = e("IFCORGANIZATION($,'ifc-import',$,$,$)")
    po = e(f"IFCPERSONANDORGANIZATION({person},{org},$)")
    app = e(f"IFCAPPLICATION({org},'1.0','ifc-import test',`ifc-import-test')".replace("`", "'"))
    hist = e(f"IFCOWNERHISTORY({po},{app},$,.ADDED.,$,$,$,1765929600)")

    ursprung = e("IFCCARTESIANPOINT((0.,0.,0.))")
    z_achse = e("IFCDIRECTION((0.,0.,1.))")
    x_achse = e("IFCDIRECTION((1.,0.,0.))")
    welt = e(f"IFCAXIS2PLACEMENT3D({ursprung},{z_achse},{x_achse})")
    kontext = e(f"IFCGEOMETRICREPRESENTATIONCONTEXT($,'Model',3,1.E-05,{welt},$)")
    koerper_kontext = e(f"IFCGEOMETRICREPRESENTATIONSUBCONTEXT('Body','Model',*,*,*,*,{kontext},$,.MODEL_VIEW.,$)")
    laenge = e("IFCSIUNIT(*,.LENGTHUNIT.,$,.METRE.)")
    flaeche = e("IFCSIUNIT(*,.AREAUNIT.,$,.SQUARE_METRE.)")
    volumen = e("IFCSIUNIT(*,.VOLUMEUNIT.,$,.CUBIC_METRE.)")
    winkel = e("IFCSIUNIT(*,.PLANEANGLEUNIT.,$,.RADIAN.)")
    einheiten = e(f"IFCUNITASSIGNMENT(({laenge},{flaeche},{volumen},{winkel}))")
    projekt = e(f"IFCPROJECT('{guid('projekt')}',{hist},'IFC Import Test',$,$,$,$,({kontext}),{einheiten})")

    def lage(relativ_zu, hoehe):
        p = e(f"IFCCARTESIANPOINT((0.,0.,{hoehe:.1f}))")
        a = e(f"IFCAXIS2PLACEMENT3D({p},$,$)")
        return e(f"IFCLOCALPLACEMENT({relativ_zu if relativ_zu else '$'},{a})")

    lage_grund = lage(None, 0.0)
    grund = e(f"IFCSITE('{guid('grund')}',{hist},'Grundstück',$,$,{lage_grund},$,$,.ELEMENT.,$,$,$,$,$)")
    lage_haus = lage(lage_grund, 0.0)
    haus = e(f"IFCBUILDING('{guid('haus')}',{hist},'Gebäude',$,$,{lage_haus},$,$,.ELEMENT.,$,$,$)")
    e(f"IFCRELAGGREGATES('{guid('rel-projekt')}',{hist},$,$,{projekt},({grund}))")
    e(f"IFCRELAGGREGATES('{guid('rel-grund')}',{hist},$,$,{grund},({haus}))")

    profil_lage = e(f"IFCAXIS2PLACEMENT2D({e('IFCCARTESIANPOINT((0.,0.))')},$)")
    profil = e(f"IFCRECTANGLEPROFILEDEF(.AREA.,'2,00 x 1,00',{profil_lage},2.,1.)")

    geschosse = []
    for i, (name, hoehe, farbe) in enumerate([("Geschoss 0", 0.0, (0.04, 0.35, 0.65)),
                                               ("Geschoss 1", 3.0, (0.0, 0.65, 0.72))]):
        lage_g = lage(lage_haus, hoehe)
        g = e(f"IFCBUILDINGSTOREY('{guid('geschoss%d' % i)}',{hist},'{name}',$,$,{lage_g},$,$,.ELEMENT.,{hoehe:.1f})")
        geschosse.append(g)
        koerper = e(f"IFCEXTRUDEDAREASOLID({profil},{welt},{z_achse},0.5)")
        rgb = e(f"IFCCOLOURRGB($,{farbe[0]},{farbe[1]},{farbe[2]})")
        stil = e(f"IFCSURFACESTYLE($,.BOTH.,({e(f'IFCSURFACESTYLESHADING({rgb},0.)')}))")
        e(f"IFCSTYLEDITEM({koerper},({stil}),$)")
        darst = e(f"IFCSHAPEREPRESENTATION({koerper_kontext},'Body','SweptSolid',({koerper}))")
        form = e(f"IFCPRODUCTDEFINITIONSHAPE($,$,({darst}))")
        lage_q = lage(lage_g, 0.0)
        quader = e(f"IFCBUILDINGELEMENTPROXY('{guid('quader%d' % i)}',{hist},'Quader {name}',$,$,{lage_q},{form},$,.ELEMENT.)")
        e(f"IFCRELCONTAINEDINSPATIALSTRUCTURE('{guid('rel-quader%d' % i)}',{hist},$,$,({quader}),{g})")
    e(f"IFCRELAGGREGATES('{guid('rel-haus')}',{hist},$,$,{haus},({','.join(geschosse)}))")

    kopf = ["ISO-10303-21;", "HEADER;",
            "FILE_DESCRIPTION(('ViewDefinition [ReferenceView_V1.2]'),'2;1');",
            "FILE_NAME('zwei_geschosse.ifc','2026-01-01T00:00:00',('Malenya'),('ifc-import'),'','ifc-import test','');",
            "FILE_SCHEMA(('IFC4'));", "ENDSEC;", "DATA;"]
    text = "\n".join(kopf + z + ["ENDSEC;", "END-ISO-10303-21;", ""])
    # IFC (STEP) ist ASCII: Umlaute als \X2\…\X0\
    roh = "".join(c if ord(c) < 128 else "\\X2\\%04X\\X0\\" % ord(c) for c in text)
    ZIEL.write_text(roh, encoding="ascii", newline="\n")
    print(f"geschrieben: {ZIEL.name} ({len(z)} Einträge)")


if __name__ == "__main__":
    main()
