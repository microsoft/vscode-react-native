<#
  Per-machine setup for a repo that uses the AI-native kit with Cursor or Copilot (Windows, PowerShell 5.1 or 7).
  Run from the repo root:
      powershell -ExecutionPolicy Bypass -File .\.ainative\setup-local.ps1
  What it does (safe to re-run; derived from AINativeStarterKit's tools/setup-local.ps1):
    1. Checks Git, Python 3.10+ and Node 20+ (Node only for the Azure DevOps MCP server).
    2. Points the hooks (.cursor/hooks.json, and the powershell commands of .github/hooks/ainative.json) at a
       Python command that works on this machine: the guard hooks need it, and a hook that cannot start
       blocks nothing.
    3. Runs `.ainative/run.py doctor`: the kit's files, the ac_trace self-check and the shell guard.
#>
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root
$problems = @()

function Write-Step($msg) { Write-Host "`n== $msg" -ForegroundColor Cyan }
function Write-Ok($msg)   { Write-Host "  [ok]   $msg" -ForegroundColor Green }
function Write-Bad($msg)  { Write-Host "  [miss] $msg" -ForegroundColor Yellow }

function Test-Cmd($exe, $cmdArgs) {
    try {
        $out = & $exe @cmdArgs 2>&1 | Out-String
        if ($LASTEXITCODE -eq 0) { return $out.Trim() }
    } catch { }
    return $null
}

Write-Step "Checking prerequisites in $Root"

$git = Test-Cmd "git" @("--version")
if ($git) { Write-Ok $git } else { Write-Bad "Git for Windows: https://git-scm.com/download/win"; $problems += "git" }

# Python: prefer 'python'; fall back to the 'py' launcher. The Microsoft Store stub fails the version check.
$pyCmd = $null
$pyVer = Test-Cmd "python" @("-c", "import sys; print('%d.%d' % sys.version_info[:2])")
if ($pyVer) { $pyCmd = "python" }
else {
    $pyVer = Test-Cmd "py" @("-3", "-c", "import sys; print('%d.%d' % sys.version_info[:2])")
    if ($pyVer) { $pyCmd = "py -3" }
}
if ($pyCmd) {
    $parts = $pyVer.Split(".")
    if ([int]$parts[0] -eq 3 -and [int]$parts[1] -ge 10) { Write-Ok "Python $pyVer (command: $pyCmd)" }
    else { Write-Bad "Python $pyVer found; 3.10+ needed"; $problems += "python" }
} else {
    Write-Bad "Python 3.10+ : https://www.python.org/downloads/ (tick 'Add python.exe to PATH'; turn off the python.exe App execution alias)"
    $problems += "python"
}

$node = Test-Cmd "node" @("--version")
if ($node) { Write-Ok "Node $node" } else { Write-Bad "Node 20+ (only needed for the Azure DevOps MCP server): https://nodejs.org" }

if (-not $pyCmd) {
    Write-Host "`nInstall Python, open a new terminal, and re-run this script." -ForegroundColor Red
    exit 1
}

$pyExe = $pyCmd.Split(" ")[0]
$pyArgs = @($pyCmd.Split(" ") | Select-Object -Skip 1)

Write-Step "Wiring the hooks to '$pyCmd'"
# Each tool's hook file and the key whose command runs on Windows (Copilot's "bash" stays python3).
$hookFiles = @(
    @{ Path = ".cursor\hooks.json"; Key = "command" },
    @{ Path = ".github\hooks\ainative.json"; Key = "powershell" }
)
$wired = 0
foreach ($hookFile in $hookFiles) {
    $hooksPath = Join-Path $Root $hookFile.Path
    if (-not (Test-Path $hooksPath)) { continue }
    $wired++
    $key = $hookFile.Key
    $hooks = [IO.File]::ReadAllText($hooksPath)
    $updated = $hooks -replace ('"' + $key + '": "(python3|python|py -3) \.ainative/'), ('"' + $key + '": "' + $pyCmd + ' .ainative/')
    if ($updated -ne $hooks) {
        [IO.File]::WriteAllText($hooksPath, $updated, (New-Object Text.UTF8Encoding($false)))
        Write-Ok "Updated $($hookFile.Path)"
    } else { Write-Ok "$($hookFile.Path) already uses '$pyCmd'" }
}
if ($wired -eq 0) {
    Write-Bad "no hook file (.cursor\hooks.json or .github\hooks\ainative.json): run ainative.py init"
    $problems += "hooks"
}

Write-Step "Kit health check"
& $pyExe @pyArgs .ainative/run.py doctor
if ($LASTEXITCODE -ne 0) { $problems += "doctor" }

if (-not $env:ADO_ORG) {
    Write-Host "`nNote: ADO_ORG is not set. Only needed for the Azure DevOps MCP server:" -ForegroundColor DarkGray
    Write-Host "      setx ADO_ORG your-org-name   (then open a new terminal)" -ForegroundColor DarkGray
}

Write-Step "Result"
if ($problems.Count -eq 0) {
    Write-Host "Ready. Open this folder in your agent tool; see docs/setup/ in the kit" -ForegroundColor Green
} else {
    Write-Host ("Fix these, then re-run: " + ($problems -join ", ")) -ForegroundColor Yellow
    exit 1
}
