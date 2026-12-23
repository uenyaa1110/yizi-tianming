# Build the WordGameTools editor plugin for UE 5.6 and install its binaries into Plugins/WordGameTools.
# Close Unreal Editor first (the DLL is locked while it runs).
$ErrorActionPreference = "Stop"
$proj   = Split-Path -Parent $PSScriptRoot
$plugin = Join-Path $proj "Plugins\WordGameTools\WordGameTools.uplugin"
$out    = Join-Path $env:TEMP "WordGameTools_Build"
$uat    = "C:\Program Files\Epic Games\UE_5.6\Engine\Build\BatchFiles\RunUAT.bat"

if (Test-Path $out) { Remove-Item $out -Recurse -Force }
& $uat BuildPlugin "-Plugin=$plugin" "-Package=$out" -TargetPlatforms=Win64
if ($LASTEXITCODE -ne 0) { throw "BuildPlugin failed with exit code $LASTEXITCODE" }

$dest = Join-Path $proj "Plugins\WordGameTools"
Copy-Item (Join-Path $out "Binaries") $dest -Recurse -Force
Write-Output "Installed binaries into $dest\Binaries"
