"""Windows-Dialog „Öffnen“ für eine oder mehrere IFC-Dateien, ohne Zusatzbibliothek.

Allplans eigener Dateidialog in der Palette nimmt nur eine Datei. Hier wird
direkt der Windows-Dialog (comdlg32, GetOpenFileNameW) aufgerufen: mehrere
Dateien auf einmal, der zuletzt benutzte Ordner wird gemerkt.
"""
from __future__ import annotations

import ctypes
import os
from ctypes import wintypes

OFN_HIDEREADONLY     = 0x00000004
OFN_NOCHANGEDIR      = 0x00000008
OFN_ALLOWMULTISELECT = 0x00000200
OFN_PATHMUSTEXIST    = 0x00000800
OFN_FILEMUSTEXIST    = 0x00001000
OFN_EXPLORER         = 0x00080000

PUFFER = 1 << 16                          # Zeichen für die gewählten Namen (viele Dateien auf einmal)
FILTER = "IFC-Dateien (*.ifc)\0*.ifc\0Alle Dateien (*.*)\0*.*\0\0"
TITEL = "IFC-Dateien importieren"


class OPENFILENAMEW(ctypes.Structure):
    # Zeichenketten als Zeiger (c_void_p): Filter und Ergebnis enthalten eingebettete Nullzeichen
    _fields_ = [("lStructSize", wintypes.DWORD), ("hwndOwner", wintypes.HWND),
                ("hInstance", wintypes.HINSTANCE), ("lpstrFilter", ctypes.c_void_p),
                ("lpstrCustomFilter", ctypes.c_void_p), ("nMaxCustFilter", wintypes.DWORD),
                ("nFilterIndex", wintypes.DWORD), ("lpstrFile", ctypes.c_void_p),
                ("nMaxFile", wintypes.DWORD), ("lpstrFileTitle", ctypes.c_void_p),
                ("nMaxFileTitle", wintypes.DWORD), ("lpstrInitialDir", ctypes.c_void_p),
                ("lpstrTitle", ctypes.c_void_p), ("Flags", wintypes.DWORD),
                ("nFileOffset", wintypes.WORD), ("nFileExtension", wintypes.WORD),
                ("lpstrDefExt", ctypes.c_void_p), ("lCustData", wintypes.LPARAM),
                ("lpfnHook", ctypes.c_void_p), ("lpTemplateName", ctypes.c_void_p),
                ("pvReserved", ctypes.c_void_p), ("dwReserved", wintypes.DWORD),
                ("FlagsEx", wintypes.DWORD)]


class DialogFehler(Exception):
    """Der Dialog ging nicht auf (nicht: Abbrechen durch den Nutzer)"""


def ergebnis_lesen(roh: str) -> list[str]:
    """Antwort des Dialogs in Pfade zerlegen.

    Eine Datei:      voller Pfad, dann zwei Nullzeichen
    Mehrere Dateien: Ordner, dann je Datei der Name, getrennt durch Nullzeichen, am Ende zwei
    """
    teile = roh.split("\0\0", 1)[0].split("\0")
    teile = [t for t in teile if t]
    if not teile:
        return []
    if len(teile) == 1:
        return [teile[0]]
    ordner = teile[0]
    return [os.path.join(ordner, n) for n in teile[1:]]


# ------------------------------------------------------------------ letzter Ordner
def _merkdatei() -> str:
    basis = os.environ.get("APPDATA") or os.path.expanduser("~")
    return os.path.join(basis, "IfcImport", "letzter_ordner.txt")


def letzter_ordner() -> str | None:
    try:
        with open(_merkdatei(), encoding="utf-8") as f:
            o = f.read().strip()
        return o if os.path.isdir(o) else None
    except OSError:
        return None


def ordner_merken(pfad: str):
    try:
        os.makedirs(os.path.dirname(_merkdatei()), exist_ok=True)
        with open(_merkdatei(), "w", encoding="utf-8") as f:
            f.write(os.path.dirname(pfad))
    except OSError:
        pass                                  # nur Komfort, darf den Import nicht stören


# ------------------------------------------------------------------ Dialog
def waehlen() -> list[str]:
    """Dialog zeigen; Liste der gewählten Dateien, leer bei Abbrechen"""

    comdlg = ctypes.WinDLL("comdlg32")
    user = ctypes.WinDLL("user32")
    comdlg.GetOpenFileNameW.argtypes = [ctypes.POINTER(OPENFILENAMEW)]
    comdlg.GetOpenFileNameW.restype = wintypes.BOOL
    comdlg.CommDlgExtendedError.restype = wintypes.DWORD
    user.GetActiveWindow.restype = wintypes.HWND

    datei = ctypes.create_unicode_buffer(PUFFER)
    filt = ctypes.create_unicode_buffer(FILTER, len(FILTER) + 1)
    titel = ctypes.create_unicode_buffer(TITEL)
    start = letzter_ordner()
    start_puffer = ctypes.create_unicode_buffer(start) if start else None

    ofn = OPENFILENAMEW()
    ofn.lStructSize = ctypes.sizeof(OPENFILENAMEW)
    ofn.hwndOwner = user.GetActiveWindow()    # Allplan bleibt gesperrt, solange der Dialog offen ist
    ofn.lpstrFilter = ctypes.addressof(filt)
    ofn.nFilterIndex = 1
    ofn.lpstrFile = ctypes.addressof(datei)
    ofn.nMaxFile = PUFFER
    ofn.lpstrInitialDir = ctypes.addressof(start_puffer) if start_puffer else None
    ofn.lpstrTitle = ctypes.addressof(titel)
    ofn.Flags = (OFN_EXPLORER | OFN_ALLOWMULTISELECT | OFN_FILEMUSTEXIST | OFN_PATHMUSTEXIST
                 | OFN_NOCHANGEDIR | OFN_HIDEREADONLY)

    if not comdlg.GetOpenFileNameW(ctypes.byref(ofn)):
        code = comdlg.CommDlgExtendedError()
        if code == 0:
            return []                         # Abbrechen
        if code == 0x3003:                    # FNERR_BUFFERTOOSMALL
            raise DialogFehler("Zu viele Dateien auf einmal gewählt. Bitte in mehreren Durchgängen importieren.")
        raise DialogFehler(f"Der Dateidialog meldet Fehler 0x{code:04X}.")

    pfade = ergebnis_lesen(ctypes.wstring_at(ctypes.addressof(datei), PUFFER))
    if pfade:
        ordner_merken(pfade[0])
    return pfade
