# Send a task to Gemini (Antigravity) and wait for its result file.
# Usage: ask_gemini.ps1 -TaskId T001_intro -Prompt "..." [-Model flash|pro] [-TimeoutSec 600]
# Gemini is told to write its answer to Tools\collab\outbox\<TaskId>.md and end it with a line: <<DONE>>
param(
    [Parameter(Mandatory)] [string] $TaskId,
    [Parameter(Mandatory)] [string] $Prompt,
    [string] $Model = "pro",
    [int] $TimeoutSec = 600
)
$ErrorActionPreference = "Stop"
$root   = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)   # project dir
$outbox = Join-Path $PSScriptRoot "outbox"
$inbox  = Join-Path $PSScriptRoot "inbox"
New-Item -ItemType Directory -Force $outbox, $inbox | Out-Null
$outFile = Join-Path $outbox "$TaskId.md"
if (Test-Path $outFile) { Remove-Item $outFile -Force }

$hub = Get-ChildItem "$env:USERPROFILE\.gemini\antigravity\daemon\hub_*.json" | Sort-Object LastWriteTime -Descending | Select-Object -First 1
if (-not $hub) { throw "Antigravity hub not running: open Antigravity first." }
$h = Get-Content $hub.FullName -Raw | ConvertFrom-Json
$env:ANTIGRAVITY_LS_ADDRESS = "127.0.0.1:$($h.httpPort)"
$env:ANTIGRAVITY_CSRF_TOKEN = $h.csrfToken

$brief = Get-Content (Join-Path $PSScriptRoot "GEMINI_ROLE.md") -Raw -Encoding UTF8
$full = @"
$brief

=== TASK $TaskId ===
$Prompt

=== OUTPUT RULES ===
Write your complete answer (Traditional Chinese for player-facing text) to this file, using your file-writing tool:
$outFile
The very last line of the file must be exactly: <<DONE>>
Do not modify any other file in the project.
"@
$inFile = Join-Path $inbox "$TaskId.md"
Set-Content -Path $inFile -Value $full -Encoding UTF8

# Only ASCII goes over the command line (cmd/.bat mangles CJK); the task itself is in the UTF-8 inbox file.
$short = "You are a sub-agent for Claude. Read the UTF-8 task file $inFile with your file-reading tool and carry out the task exactly as it says, including writing the result file it names. Do not ask questions; make reasonable choices yourself."
$agentapi = "$env:USERPROFILE\.gemini\antigravity\bin\agentapi.bat"
$resp = & $agentapi new-conversation "--model=$Model" "--title=Claude collab $TaskId" $short | Out-String
if ($resp -notmatch '"conversationId"') { throw "agentapi failed: $resp" }

$deadline = (Get-Date).AddSeconds($TimeoutSec)
while ((Get-Date) -lt $deadline) {
    if (Test-Path $outFile) {
        $txt = Get-Content $outFile -Raw -Encoding UTF8
        if ($txt -match '<<DONE>>\s*$') { Write-Output $txt; exit 0 }
    }
    Start-Sleep 5
}
Write-Output "TIMEOUT: no finished result at $outFile after $TimeoutSec s"
exit 2
