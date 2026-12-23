# Close this project's Unreal Editor, rebuild the WordGameTools plugin, relaunch the editor on L_Game and wait for MCP.
$ErrorActionPreference = "Stop"
$proj = Split-Path -Parent $PSScriptRoot
$uproject = Join-Path $proj "The_word_game.uproject"
Get-CimInstance Win32_Process -Filter "Name='UnrealEditor.exe'" |
    Where-Object { $_.CommandLine -like "*The_word_game.uproject*" } |
    ForEach-Object { Stop-Process -Id $_.ProcessId -Force }
Start-Sleep 5
$log = & (Join-Path $PSScriptRoot "build_plugin.ps1") 2>&1
$log | Select-String -Pattern "error C|error:|BUILD SUCCESSFUL|Installed binaries" | Select-Object -Last 20 | ForEach-Object { $_.Line }
if (-not ($log -match "BUILD SUCCESSFUL")) { throw "plugin build failed" }
Start-Process "C:\Program Files\Epic Games\UE_5.6\Engine\Binaries\Win64\UnrealEditor.exe" -ArgumentList "`"$uproject`" /Game/L_Game" | Out-Null
Push-Location (Join-Path $PSScriptRoot "unreal_mcp")
for ($i = 0; $i -lt 48; $i++) {
    Start-Sleep 5
    $r = & ".venv\Scripts\python.exe" -c "import server; print(server.ue_get_status())" | Out-String
    if ($r -match '"connected": true') { break }
}
Pop-Location
"editor connected: $($r -match '"connected": true')"
