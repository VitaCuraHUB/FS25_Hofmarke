# make-symbole.ps1: zeichnet die Hofmarke (Siegel mit Hofgiebel und Aehre) als PNG und wandelt sie in DDS (DXT5) um.
# Ergebnis: icon_hofmarke.dds (Mod-Symbol, farbig), bilder/brand_hofmarke.dds (512x256, Marke im Baumenue), bilder/tabHofmarke.dds (512x512, Reiter)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing
$w = Split-Path $PSScriptRoot; $b = Join-Path $w 'bilder'
function New-Bild([int]$x, [int]$y) { $bm = New-Object Drawing.Bitmap $x, $y, ([Drawing.Imaging.PixelFormat]::Format32bppArgb); $g = [Drawing.Graphics]::FromImage($bm); $g.SmoothingMode = 'AntiAlias'; $g.TextRenderingHint = 'AntiAlias'; $g.Clear([Drawing.Color]::Transparent); $bm; $g }
function Draw-Siegel($g, [single]$cx, [single]$cy, [single]$r, $farbe, [single]$dick, [bool]$ring) {
    $p = New-Object Drawing.Pen $farbe, $dick; $p.StartCap = 'Round'; $p.EndCap = 'Round'; $p.LineJoin = 'Round'
    $f = New-Object Drawing.SolidBrush $farbe
    if ($ring) { $g.DrawEllipse($p, $cx - $r, $cy - $r, 2 * $r, 2 * $r) }
    $k = $r * 0.62
    # Hofgiebel
    $g.DrawLines($p, [Drawing.PointF[]]@((New-Object Drawing.PointF ($cx - $k), ($cy - $k * 0.05)), (New-Object Drawing.PointF $cx, ($cy - $k * 0.95)), (New-Object Drawing.PointF ($cx + $k), ($cy - $k * 0.05))))
    $g.DrawLines($p, [Drawing.PointF[]]@((New-Object Drawing.PointF ($cx - $k * 0.72), ($cy - $k * 0.2)), (New-Object Drawing.PointF ($cx - $k * 0.72), ($cy + $k * 0.92)), (New-Object Drawing.PointF ($cx + $k * 0.72), ($cy + $k * 0.92)), (New-Object Drawing.PointF ($cx + $k * 0.72), ($cy - $k * 0.2))))
    # Aehre im Haus
    $g.DrawLine($p, $cx, ($cy + $k * 0.78), $cx, ($cy - $k * 0.3))
    foreach ($i in 0..2) { $y = $cy - $k * 0.12 + $i * $k * 0.27
        foreach ($s in -1, 1) { $st = $g.Save(); $g.TranslateTransform($cx + $s * $k * 0.2, $y); $g.RotateTransform($s * 40); $g.FillEllipse($f, -$k * 0.075, -$k * 0.19, $k * 0.15, $k * 0.36); $g.Restore($st) } }
    $g.FillEllipse($f, $cx - $k * 0.08, $cy - $k * 0.56, $k * 0.16, $k * 0.34)
}
$hell = [Drawing.Color]::FromArgb(255, 238, 240, 230)
# Marke 512x256
$bm, $g = New-Bild 512 256
Draw-Siegel $g 256 88 78 $hell 9 $true
$schrift = New-Object Drawing.Font 'Segoe UI', 44, ([Drawing.FontStyle]::Bold), ([Drawing.GraphicsUnit]::Pixel)
$sf = New-Object Drawing.StringFormat; $sf.Alignment = 'Center'
$g.DrawString('HOFMARKE', $schrift, (New-Object Drawing.SolidBrush $hell), 256, 182, $sf)
$bm.Save((Join-Path $b 'brand_hofmarke.png'))
# Reiter 512x512
$bm, $g = New-Bild 512 512
Draw-Siegel $g 256 256 205 $hell 15 $true
$bm.Save((Join-Path $b 'tabHofmarke.png'))
# Mod-Symbol 512x512
$bm, $g = New-Bild 512 512
$g.Clear([Drawing.Color]::FromArgb(255, 46, 74, 38))
$g.FillEllipse((New-Object Drawing.SolidBrush ([Drawing.Color]::FromArgb(255, 150, 52, 38))), 46, 46, 420, 420)
Draw-Siegel $g 256 256 180 ([Drawing.Color]::FromArgb(255, 246, 236, 208)) 14 $true
$bm.Save((Join-Path $b 'icon_hofmarke.png'))
