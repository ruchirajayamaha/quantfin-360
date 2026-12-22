<#
.SYNOPSIS
  List every measure that the open Power BI Desktop model cannot evaluate.

  The offline TMDL validator checks structure, not DAX syntax. For example, "VAR Status" passes the
  validator but fails in the engine because STATUS is a reserved word. This read-only check asks the
  running engine for the state of each measure. Exit code 1 if any measure has an error.

.EXAMPLE
  .\scripts\check_measure_state.ps1
#>
[CmdletBinding()]
param([string]$PowerBIBin = 'C:\Program Files\Microsoft Power BI Desktop\bin')
$ErrorActionPreference = 'Stop'
$null = [Reflection.Assembly]::LoadFrom((Join-Path $PowerBIBin 'Microsoft.PowerBI.AdomdClient.dll'))
$ws = Join-Path $env:LOCALAPPDATA 'Microsoft\Power BI Desktop\AnalysisServicesWorkspaces'
$portFile = Get-ChildItem $ws -Recurse -Filter 'msmdsrv.port.txt' -ErrorAction SilentlyContinue |
    Sort-Object LastWriteTime -Descending | Select-Object -First 1
if (-not $portFile) { throw 'No running Power BI Desktop engine found (open the project first).' }
$port = [int]((Get-Content $portFile.FullName -Raw -Encoding Unicode).Trim())
$conn = New-Object Microsoft.AnalysisServices.AdomdClient.AdomdConnection("Data Source=localhost:$port")
$conn.Open()
try {
    $cmd = $conn.CreateCommand()
    $cmd.CommandText = 'SELECT [Name], [State], [ErrorMessage] FROM $SYSTEM.TMSCHEMA_MEASURES'
    $reader = $cmd.ExecuteReader(); $total = 0; $bad = 0
    while ($reader.Read()) {
        $total++
        if ([int]$reader.GetValue(1) -ne 1) { $bad++; Write-Output ("ERROR  {0}: {1}" -f $reader.GetValue(0), $reader.GetValue(2)) }
    }
    $reader.Close()
}
finally { $conn.Close() }
Write-Output "$total measures checked, $bad with errors"
if ($bad) { exit 1 }
