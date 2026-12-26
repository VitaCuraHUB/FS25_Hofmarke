# Baut dist\FS25_Hofmarke.zip (Dateien im Wurzelverzeichnis des Zips, wiederholbar gleich) und gibt SHA-256 aus.
# Aufruf: powershell -ExecutionPolicy Bypass -File tools\build.ps1 [-OhneTests] [-Rezepte <json>]   (-Rezepte uebernimmt die Zeilen nach config\rezepte.json)
param([switch]$OhneTests, [string]$Rezepte = '')
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.IO.Compression
Add-Type -AssemblyName System.IO.Compression.FileSystem
$root = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$py = 'C:\GameServer\tools\venv-lua\Scripts\python.exe'
& $py -I -X utf8 (Join-Path $root 'tools\baue.py') $(if ($Rezepte) { @('--rezepte', $Rezepte, '--uebernimm') })
if ($LASTEXITCODE -ne 0) { throw 'baue.py fehlgeschlagen' }
if (-not $OhneTests -and (Test-Path (Join-Path $root 'tests\pruefe.py'))) {
    & $py -I -X utf8 (Join-Path $root 'tests\pruefe.py'); if ($LASTEXITCODE -ne 0) { throw 'Tests fehlgeschlagen - nicht gebaut' }
}
$dist = Join-Path $root 'dist'; New-Item -ItemType Directory $dist -Force | Out-Null
$zipPath = Join-Path $dist 'FS25_Hofmarke.zip'; if (Test-Path $zipPath) { Remove-Item $zipPath -Force }
$files = @('modDesc.xml', 'fillTypes.xml', 'icon_hofmarke.dds')
foreach ($d in 'placeables', 'pallets', 'l10n', 'scripts', 'images') { $p = Join-Path $root $d; if (Test-Path $p) { $files += Get-ChildItem $p -File | Sort-Object Name | ForEach-Object { $d + '/' + $_.Name } } }
$fs = [IO.File]::Open($zipPath, [IO.FileMode]::CreateNew); $zip = New-Object IO.Compression.ZipArchive($fs, [IO.Compression.ZipArchiveMode]::Create)
try { foreach ($f in $files) { $e = $zip.CreateEntry($f, [IO.Compression.CompressionLevel]::Optimal); $e.LastWriteTime = [DateTimeOffset]'2026-01-01T00:00:00Z'; $s = $e.Open(); $b = [IO.File]::ReadAllBytes((Join-Path $root ($f -replace '/', '\'))); $s.Write($b, 0, $b.Length); $s.Close() } } finally { $zip.Dispose(); $fs.Close() }
"$zipPath  $($files.Count) Dateien"; "SHA-256: " + (Get-FileHash $zipPath).Hash
