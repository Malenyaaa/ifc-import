# Symbole des IFC-Imports zeichnen: Actionbar 24/128 px (hell + _dark) und Bibliothekskachel 120 x 80.
# Motiv: Blatt mit Eselsohr, darauf "IFC" (nur ab 128 px), blauer Pfeil nach unten in eine Schale.
# Gezeichnet 4-fach, dann hochwertig verkleinert. Aufruf: powershell -ExecutionPolicy Bypass -File symbole_zeichnen.ps1
$ErrorActionPreference = "Stop"
Add-Type -AssemblyName System.Drawing
$ziel = Join-Path $PSScriptRoot "symbole"
New-Item -ItemType Directory -Force $ziel | Out-Null

function Get-Farbe([string]$hex) { [System.Drawing.ColorTranslator]::FromHtml($hex) }

# Farben je Schema: Blatt, Linie, Schrift, Pfeil, Schale
$schema = @{
    hell   = @{ Blatt = "#ffffff"; Linie = "#45494c"; Schrift = "#2f3133"; Pfeil = "#0065cb"; Schale = "#45494c" }
    dunkel = @{ Blatt = "#45494c"; Linie = "#d0d0d0"; Schrift = "#f0f0f0"; Pfeil = "#3d8fe6"; Schale = "#d0d0d0" }
}

function New-Bild([int]$b, [int]$h, [hashtable]$f, [bool]$mitText, [string]$datei) {
    $S = 4
    $WG = $b * $S; $HG = $h * $S
    $gross = New-Object System.Drawing.Bitmap $WG, $HG, ([System.Drawing.Imaging.PixelFormat]::Format32bppArgb)
    $g = [System.Drawing.Graphics]::FromImage($gross)
    $g.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::AntiAlias
    $g.TextRenderingHint = [System.Drawing.Text.TextRenderingHint]::AntiAliasGridFit
    $g.Clear([System.Drawing.Color]::Transparent)

    # Einheit: das Motiv steht in einem Quadrat der Kantenlaenge q, mittig
    $q = [Math]::Min($WG, $HG)
    $x0 = ($WG - $q) / 2; $y0 = ($HG - $q) / 2
    function P([double]$x, [double]$y) { New-Object System.Drawing.PointF ([single]($x0 + $x * $q)), ([single]($y0 + $y * $q)) }
    $dick = [single]([Math]::Max($q * 0.055, 2 * $S))

    # Blatt mit Eselsohr
    $blatt = New-Object System.Drawing.Drawing2D.GraphicsPath
    $blatt.AddPolygon([System.Drawing.PointF[]]@((P 0.18 0.06), (P 0.62 0.06), (P 0.82 0.26), (P 0.82 0.70), (P 0.18 0.70)))
    $g.FillPath((New-Object System.Drawing.SolidBrush (Get-Farbe $f.Blatt)), $blatt)
    $stift = New-Object System.Drawing.Pen (Get-Farbe $f.Linie), $dick
    $stift.LineJoin = [System.Drawing.Drawing2D.LineJoin]::Round
    $g.DrawPath($stift, $blatt)
    $g.DrawLines($stift, [System.Drawing.PointF[]]@((P 0.62 0.06), (P 0.62 0.26), (P 0.82 0.26)))

    if ($mitText) {
        $schrift = New-Object System.Drawing.Font "Segoe UI", ([single]($q * 0.15)), ([System.Drawing.FontStyle]::Bold), ([System.Drawing.GraphicsUnit]::Pixel)
        $fmt = New-Object System.Drawing.StringFormat
        $fmt.Alignment = [System.Drawing.StringAlignment]::Center
        $fmt.LineAlignment = [System.Drawing.StringAlignment]::Center
        $r = New-Object System.Drawing.RectangleF ([single]($x0 + 0.18 * $q)), ([single]($y0 + 0.26 * $q)), ([single](0.64 * $q)), ([single](0.2 * $q))
        $g.DrawString("IFC", $schrift, (New-Object System.Drawing.SolidBrush (Get-Farbe $f.Schrift)), $r, $fmt)
    }

    # Schale unten
    $schale = New-Object System.Drawing.Pen (Get-Farbe $f.Schale), $dick
    $schale.StartCap = [System.Drawing.Drawing2D.LineCap]::Round
    $schale.EndCap = [System.Drawing.Drawing2D.LineCap]::Round
    $schale.LineJoin = [System.Drawing.Drawing2D.LineJoin]::Round
    $g.DrawLines($schale, [System.Drawing.PointF[]]@((P 0.10 0.80), (P 0.10 0.94), (P 0.90 0.94), (P 0.90 0.80)))

    # Pfeil nach unten, blau, ueber dem Blatt bis in die Schale
    $pfeil = New-Object System.Drawing.Drawing2D.GraphicsPath
    $pfeil.AddPolygon([System.Drawing.PointF[]]@(
        (P 0.42 0.44), (P 0.58 0.44), (P 0.58 0.66), (P 0.72 0.66), (P 0.50 0.88), (P 0.28 0.66), (P 0.42 0.66)))
    $g.FillPath((New-Object System.Drawing.SolidBrush (Get-Farbe $f.Pfeil)), $pfeil)
    $rand = New-Object System.Drawing.Pen (Get-Farbe $f.Blatt), ([single]($dick * 0.6))
    $rand.LineJoin = [System.Drawing.Drawing2D.LineJoin]::Round
    $g.DrawPath($rand, $pfeil)
    $g.Dispose()

    $klein = New-Object System.Drawing.Bitmap $b, $h, ([System.Drawing.Imaging.PixelFormat]::Format32bppArgb)
    $k = [System.Drawing.Graphics]::FromImage($klein)
    $k.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
    $k.PixelOffsetMode = [System.Drawing.Drawing2D.PixelOffsetMode]::HighQuality
    $k.Clear([System.Drawing.Color]::Transparent)
    $k.DrawImage($gross, 0, 0, $b, $h)
    $k.Dispose(); $gross.Dispose()
    $klein.Save((Join-Path $ziel $datei), [System.Drawing.Imaging.ImageFormat]::Png)
    $klein.Dispose()
    Write-Output "geschrieben: $datei"
}

New-Bild 24 24 $schema.hell $false "IfcImport_24.png"
New-Bild 24 24 $schema.dunkel $false "IfcImport_24_dark.png"
New-Bild 128 128 $schema.hell $true "IfcImport_128.png"
New-Bild 128 128 $schema.dunkel $true "IfcImport_128_dark.png"
New-Bild 120 80 $schema.hell $true "IfcImport_kachel.png"
