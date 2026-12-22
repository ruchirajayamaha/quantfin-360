<#
.SYNOPSIS
  Validate a TMDL semantic-model folder with the TMDL serializer that ships with the
  installed Power BI Desktop (Microsoft.PowerBI.Tabular.dll). Read-only.

.EXAMPLE
  .\scripts\validate_tmdl.ps1 -Path .\sandbox\pbip_smoke_test\project\QF360_Smoke.SemanticModel\definition
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)][string]$Path,
    [string]$PowerBIBin = 'C:\Program Files\Microsoft Power BI Desktop\bin'
)
$ErrorActionPreference = 'Stop'
$dll = Join-Path $PowerBIBin 'Microsoft.PowerBI.Tabular.dll'
if (-not (Test-Path $dll)) { throw "TMDL library not found: $dll" }
$null = [Reflection.Assembly]::LoadFrom($dll)
$full = (Resolve-Path $Path).Path

try {
    $db = [Microsoft.AnalysisServices.Tabular.TmdlSerializer]::DeserializeDatabaseFromFolder($full)
} catch {
    $e = $_.Exception
    while ($e.InnerException) { $e = $e.InnerException }
    Write-Host "TMDL INVALID: $($e.GetType().Name): $($e.Message)" -ForegroundColor Red
    exit 1
}

$m = $db.Model
Write-Host "TMDL OK: compatibilityLevel $($db.CompatibilityLevel), culture $($m.Culture)"
foreach ($t in $m.Tables) {
    $cols = ($t.Columns | Where-Object { $_.Type -ne 'RowNumber' } | ForEach-Object { $_.Name }) -join ', '
    Write-Host ("  table {0}: {1} columns [{2}], {3} measures, {4} partitions" -f `
        $t.Name, ($t.Columns | Where-Object { $_.Type -ne 'RowNumber' }).Count, $cols, $t.Measures.Count, $t.Partitions.Count)
    foreach ($ms in $t.Measures) { Write-Host "    measure [$($ms.Name)] = $($ms.Expression.Trim())" }
}
foreach ($x in $m.Expressions) { Write-Host "  expression $($x.Name) ($($x.Kind))" }
foreach ($r in $m.Relationships) { Write-Host "  relationship $($r.FromTable.Name)[$($r.FromColumn.Name)] -> $($r.ToTable.Name)[$($r.ToColumn.Name)]" }

# Structural validation offered by TOM (if this library version exposes it)
$validate = $m.GetType().GetMethod('Validate', [Type[]]@())
if ($validate) {
    $result = $validate.Invoke($m, @())
    $errors = @($result.Errors)
    if ($errors.Count -gt 0) {
        $errors | ForEach-Object { Write-Host "  VALIDATION ERROR: $($_.Message)" -ForegroundColor Red }
        exit 1
    }
    Write-Host '  TOM Model.Validate(): no errors'
}
exit 0
