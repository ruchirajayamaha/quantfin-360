<#
.SYNOPSIS
  Create or refresh the project-local Python environment for QUANTFIN 360.

.DESCRIPTION
  Everything stays inside the project folder:
    .tools\python   - uv-managed Python 3.12 interpreter
    .uv-cache       - uv package cache
    .venv           - virtual environment (packages pinned by uv.lock)
  Global Python, Anaconda and the user-level uv cache are not touched.
#>
[CmdletBinding()]
param(
    [switch]$Upgrade   # re-resolve dependency versions (rewrites uv.lock)
)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

$env:UV_PYTHON_INSTALL_DIR = Join-Path $root '.tools\python'
$env:UV_CACHE_DIR          = Join-Path $root '.uv-cache'
$env:UV_PYTHON_PREFERENCE  = 'only-managed'
$env:UV_LINK_MODE          = 'copy'

if (-not (Get-Command uv -ErrorAction SilentlyContinue)) {
    throw 'uv is not on PATH. Install it from https://docs.astral.sh/uv/ and re-run.'
}

# uv writes progress to stderr; Windows PowerShell 5.1 would treat that as an error
# under 'Stop', so native calls run under 'Continue' and are checked by exit code.
function Invoke-Uv {
    param([Parameter(ValueFromRemainingArguments = $true)][string[]]$UvArgs)
    $prev = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    try { & uv @UvArgs 2>&1 | ForEach-Object { "$_" } }
    finally { $ErrorActionPreference = $prev }
    if ($LASTEXITCODE -ne 0) { throw "uv $($UvArgs -join ' ') failed with exit code $LASTEXITCODE" }
}

Write-Host '==> Installing Python 3.12 into .tools\python (project-local)'
Invoke-Uv python install 3.12

if ($Upgrade) {
    Write-Host '==> Re-resolving dependencies'
    Invoke-Uv lock --upgrade
}

Write-Host '==> Syncing .venv from uv.lock'
Invoke-Uv sync

Write-Host '==> Exporting pinned requirements.txt'
Invoke-Uv export --format requirements-txt --no-hashes --no-emit-project --output-file requirements.txt | Out-Null

& "$root\.venv\Scripts\python.exe" -c "import sys; print('Environment ready:', sys.executable, sys.version.split()[0])"
