# Symbole des IFC-Imports aus einer Bildvorlage: Actionbar 24/128 px (hell + _dark) und Bibliothekskachel 120 x 80.
# Die Vorlage hat einen einfarbigen Hintergrund; er wird durchsichtig gemacht (Farbe aus der Ecke oben links),
# Kantenpixel werden entmischt, dann wird auf das Zeichen zugeschnitten und quadratisch verkleinert.
# Aufruf: powershell -ExecutionPolicy Bypass -File symbole_aus_bild.ps1 [-Vorlage <bild>]
param([string]$Vorlage = "")
$ErrorActionPreference = "Stop"
Add-Type -AssemblyName System.Drawing
$ziel = Join-Path $PSScriptRoot "symbole"
$quelle = Join-Path $ziel "IfcImport_vorlage.png"

# ---------------------------------------------------------------- 1. Vorlage freistellen und zuschneiden
if ($Vorlage) {
    $bild = [System.Drawing.Bitmap]::FromFile((Resolve-Path $Vorlage))
    $w = $bild.Width; $hh = $bild.Height
    $rect = New-Object System.Drawing.Rectangle 0, 0, $w, $hh
    $daten = $bild.LockBits($rect, [System.Drawing.Imaging.ImageLockMode]::ReadOnly, [System.Drawing.Imaging.PixelFormat]::Format32bppArgb)
    $px = New-Object byte[] ($daten.Stride * $hh)
    [System.Runtime.InteropServices.Marshal]::Copy($daten.Scan0, $px, 0, $px.Length)
    $schritt = $daten.Stride
    $bild.UnlockBits($daten); $bild.Dispose()

    $hgB = [double]$px[0]; $hgG = [double]$px[1]; $hgR = [double]$px[2]   # BGRA
    $schwelle = 40.0
    $minX = $w; $minY = $hh; $maxX = -1; $maxY = -1
    for ($y = 0; $y -lt $hh; $y++) {
        $z = $y * $schritt
        for ($x = 0; $x -lt $w; $x++) {
            $i = $z + 4 * $x
            $d = [Math]::Max([Math]::Abs($px[$i] - $hgB), [Math]::Max([Math]::Abs($px[$i + 1] - $hgG), [Math]::Abs($px[$i + 2] - $hgR)))
            if ($d -gt 6) {
                if ($x -lt $minX) { $minX = $x }; if ($x -gt $maxX) { $maxX = $x }
                if ($y -lt $minY) { $minY = $y }; if ($y -gt $maxY) { $maxY = $y }
            }
        }
    }
    if ($maxX -lt 0) { throw "In der Vorlage ist nichts ausser Hintergrund." }
    $rand = 2
    $minX = [Math]::Max(0, $minX - $rand); $minY = [Math]::Max(0, $minY - $rand)
    $maxX = [Math]::Min($w - 1, $maxX + $rand); $maxY = [Math]::Min($hh - 1, $maxY + $rand)
    $bw = $maxX - $minX + 1; $bh = $maxY - $minY + 1
    $seite = [Math]::Max($bw, $bh)
    $aus = New-Object System.Drawing.Bitmap $seite, $seite, ([System.Drawing.Imaging.PixelFormat]::Format32bppArgb)
    $ad = $aus.LockBits((New-Object System.Drawing.Rectangle 0, 0, $seite, $seite), [System.Drawing.Imaging.ImageLockMode]::WriteOnly, [System.Drawing.Imaging.PixelFormat]::Format32bppArgb)
    $ap = New-Object byte[] ($ad.Stride * $seite)
    $ox = [int](($seite - $bw) / 2); $oy = [int](($seite - $bh) / 2)
    for ($y = 0; $y -lt $bh; $y++) {
        for ($x = 0; $x -lt $bw; $x++) {
            $i = ($y + $minY) * $schritt + 4 * ($x + $minX)
            $b = [double]$px[$i]; $g = [double]$px[$i + 1]; $r = [double]$px[$i + 2]
            $d = [Math]::Max([Math]::Abs($b - $hgB), [Math]::Max([Math]::Abs($g - $hgG), [Math]::Abs($r - $hgR)))
            $a = [Math]::Min(1.0, $d / $schwelle)
            if ($a -le 0.02) { continue }
            # entmischen: Pixel = a * Farbe + (1 - a) * Hintergrund
            $nb = [Math]::Max(0, [Math]::Min(255, ($b - (1 - $a) * $hgB) / $a))
            $ng = [Math]::Max(0, [Math]::Min(255, ($g - (1 - $a) * $hgG) / $a))
            $nr = [Math]::Max(0, [Math]::Min(255, ($r - (1 - $a) * $hgR) / $a))
            $j = ($y + $oy) * $ad.Stride + 4 * ($x + $ox)
            $ap[$j] = [byte]$nb; $ap[$j + 1] = [byte]$ng; $ap[$j + 2] = [byte]$nr; $ap[$j + 3] = [byte]([Math]::Round($a * 255))
        }
    }
    [System.Runtime.InteropServices.Marshal]::Copy($ap, 0, $ad.Scan0, $ap.Length)
    $aus.UnlockBits($ad)
    $aus.Save($quelle, [System.Drawing.Imaging.ImageFormat]::Png); $aus.Dispose()
    Write-Output "Vorlage freigestellt: $seite x $seite px -> IfcImport_vorlage.png"
}
if (-not (Test-Path $quelle)) { throw "Keine Vorlage: einmal mit -Vorlage <bild> aufrufen." }

# ---------------------------------------------------------------- 2. Dunkle Vorlage: Pfeil hellgrau mit Schatten
# Der Pfeil ist rot wie der rote Ring. Er ist die zusammenhaengende rote Flaeche, die unten links beginnt
# (Saatpunkt: rotes Pixel in der linken Haelfte, unterhalb der Mitte); nur sie wird umgefaerbt.
$quelle_dunkel = Join-Path $ziel "IfcImport_vorlage_dark.png"
$v = [System.Drawing.Bitmap]::FromFile($quelle)
$n = $v.Width
$vd = $v.LockBits((New-Object System.Drawing.Rectangle 0, 0, $n, $n), [System.Drawing.Imaging.ImageLockMode]::ReadOnly, [System.Drawing.Imaging.PixelFormat]::Format32bppArgb)
$vp = New-Object byte[] ($vd.Stride * $n); $vs = $vd.Stride
[System.Runtime.InteropServices.Marshal]::Copy($vd.Scan0, $vp, 0, $vp.Length)
$v.UnlockBits($vd); $v.Dispose()
function Ist-Rot([int]$x, [int]$y) {
    $i = $y * $vs + 4 * $x
    ($vp[$i + 3] -gt 20) -and (([int]$vp[$i + 2] - [Math]::Max([int]$vp[$i + 1], [int]$vp[$i])) -gt 60)
}
$saat = $null
for ($y = $n - 1; $y -ge [int]($n / 2) -and -not $saat; $y--) {
    for ($x = 0; $x -lt [int]($n / 2); $x++) { if (Ist-Rot $x $y) { $saat = @($x, $y); break } } }
if (-not $saat) { throw "Kein roter Pfeil unten links in der Vorlage gefunden." }
$gesehen = New-Object 'bool[]' ($n * $n)
$stapel = New-Object System.Collections.Generic.Stack[int]
$stapel.Push($saat[1] * $n + $saat[0]); $gesehen[$saat[1] * $n + $saat[0]] = $true
$anzahl = 0
while ($stapel.Count) {
    $k = $stapel.Pop(); $x = $k % $n; $y = [int][Math]::Floor($k / $n)
    $i = $y * $vs + 4 * $x
    $anzahl++
    for ($dy = -1; $dy -le 1; $dy++) { for ($dx = -1; $dx -le 1; $dx++) {
        $xx = $x + $dx; $yy = $y + $dy
        if ($xx -lt 0 -or $yy -lt 0 -or $xx -ge $n -or $yy -ge $n) { continue }
        $kk = $yy * $n + $xx
        if (-not $gesehen[$kk] -and (Ist-Rot $xx $yy)) { $gesehen[$kk] = $true; $stapel.Push($kk) } } }
}
# Pfeil hellgrau (#e8e8e8) mit hartem Schatten unten rechts (4/5 px bei 175 px Vorlage, 60 % Schwarz)
for ($k = 0; $k -lt $n * $n; $k++) {
    if (-not $gesehen[$k]) { continue }
    $xx = ($k % $n) + 4; $yy = [int][Math]::Floor($k / $n) + 5
    if ($xx -lt $n -and $yy -lt $n -and -not $gesehen[$yy * $n + $xx]) {
        $i = $yy * $vs + 4 * $xx; $vp[$i] = 0; $vp[$i + 1] = 0; $vp[$i + 2] = 0; $vp[$i + 3] = 150 }
}
for ($k = 0; $k -lt $n * $n; $k++) {
    if (-not $gesehen[$k]) { continue }
    $i = [int][Math]::Floor($k / $n) * $vs + 4 * ($k % $n)
    $vp[$i] = 0xe8; $vp[$i + 1] = 0xe8; $vp[$i + 2] = 0xe8; $vp[$i + 3] = 255
}
$dunkel = New-Object System.Drawing.Bitmap $n, $n, ([System.Drawing.Imaging.PixelFormat]::Format32bppArgb)
$dd = $dunkel.LockBits((New-Object System.Drawing.Rectangle 0, 0, $n, $n), [System.Drawing.Imaging.ImageLockMode]::WriteOnly, [System.Drawing.Imaging.PixelFormat]::Format32bppArgb)
[System.Runtime.InteropServices.Marshal]::Copy($vp, 0, $dd.Scan0, $vp.Length)
$dunkel.UnlockBits($dd); $dunkel.Save($quelle_dunkel, [System.Drawing.Imaging.ImageFormat]::Png); $dunkel.Dispose()
Write-Output "Pfeil hellgrau mit Schatten: $anzahl Pixel -> IfcImport_vorlage_dark.png"

# ---------------------------------------------------------------- 3. Groessen
function New-Groesse([int]$b, [int]$h, [double]$anteil, [string]$datei, [string]$von = $quelle) {
    $v = [System.Drawing.Image]::FromFile($von)
    $bmp = New-Object System.Drawing.Bitmap $b, $h, ([System.Drawing.Imaging.PixelFormat]::Format32bppArgb)
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    $g.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
    $g.PixelOffsetMode = [System.Drawing.Drawing2D.PixelOffsetMode]::HighQuality
    $g.Clear([System.Drawing.Color]::Transparent)
    $s = [Math]::Min($b, $h) * $anteil
    $g.DrawImage($v, [single](($b - $s) / 2), [single](($h - $s) / 2), [single]$s, [single]$s)
    $g.Dispose(); $v.Dispose()
    $bmp.Save((Join-Path $ziel $datei), [System.Drawing.Imaging.ImageFormat]::Png); $bmp.Dispose()
    Write-Output "geschrieben: $datei"
}
# Dunkle Fassung (Actionbar im dunklen Farbschema): Pfeil hellgrau mit Schatten
New-Groesse 24 24 1.0 "IfcImport_24.png"
New-Groesse 24 24 1.0 "IfcImport_24_dark.png" $quelle_dunkel
New-Groesse 128 128 0.94 "IfcImport_128.png"
New-Groesse 128 128 0.94 "IfcImport_128_dark.png" $quelle_dunkel
New-Groesse 120 80 0.9 "IfcImport_kachel.png"
