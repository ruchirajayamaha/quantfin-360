<#
.SYNOPSIS
  Run DAX queries against the model open in Power BI Desktop and save the results as JSON.

  Read-only: uses the ADOMD.NET client that ships with Power BI Desktop. Each *.dax file holds one
  query (EVALUATE ...). Doubles are written with 17 significant digits so that Python can compare
  them with the reference values at 1e-9. Elapsed time per query is recorded.

.EXAMPLE
  .\scripts\run_dax.ps1 -Path .\tests\powerbi\dax -Out .\docs\powerbi\evidence\stage09_dax_results.json
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)][string]$Path,
    [Parameter(Mandatory = $true)][string]$Out,
    [string]$PowerBIBin = 'C:\Program Files\Microsoft Power BI Desktop\bin',
    [int]$TimeoutSeconds = 300
)
$ErrorActionPreference = 'Stop'
$null = [Reflection.Assembly]::LoadFrom((Join-Path $PowerBIBin 'Microsoft.PowerBI.AdomdClient.dll'))
$inv = [Globalization.CultureInfo]::InvariantCulture

$ws = Join-Path $env:LOCALAPPDATA 'Microsoft\Power BI Desktop\AnalysisServicesWorkspaces'
$portFile = Get-ChildItem $ws -Recurse -Filter 'msmdsrv.port.txt' -ErrorAction SilentlyContinue |
    Sort-Object LastWriteTime -Descending | Select-Object -First 1
if (-not $portFile) { throw 'No running Power BI Desktop engine found (open the project first).' }
$port = [int]((Get-Content $portFile.FullName -Raw -Encoding Unicode).Trim())
$conn = New-Object Microsoft.AnalysisServices.AdomdClient.AdomdConnection("Data Source=localhost:$port")
$conn.Open()

function ConvertTo-JsonScalar($v) {
    if ($null -eq $v -or $v -is [DBNull]) { return 'null' }
    if ($v -is [bool]) { return $v.ToString().ToLowerInvariant() }
    if ($v -is [datetime]) { return '"' + $v.ToString('yyyy-MM-dd', $inv) + '"' }
    if ($v -is [double] -or $v -is [single]) {
        if ([double]::IsNaN($v) -or [double]::IsInfinity($v)) { return '"' + $v.ToString($inv) + '"' }
        return ([double]$v).ToString('G17', $inv)
    }
    if ($v -is [string]) { return (ConvertTo-Json $v -Compress) }
    return $v.ToString($inv)
}

$files = if (Test-Path $Path -PathType Container) { Get-ChildItem $Path -Filter *.dax | Sort-Object Name } else { Get-Item $Path }
$parts = @()
try {
    foreach ($f in $files) {
        $cmd = $conn.CreateCommand()
        $cmd.CommandText = [IO.File]::ReadAllText($f.FullName)
        $cmd.CommandTimeout = $TimeoutSeconds
        $sw = [Diagnostics.Stopwatch]::StartNew()
        try {
            $reader = $cmd.ExecuteReader()
            $names = 0..($reader.FieldCount - 1) | ForEach-Object { $reader.GetName($_) -replace '^.*\[(.+)\]$', '$1' }
            $rows = New-Object Collections.Generic.List[string]
            while ($reader.Read()) {
                $rows.Add('[' + ((0..($reader.FieldCount - 1) | ForEach-Object { ConvertTo-JsonScalar $reader.GetValue($_) }) -join ',') + ']')
            }
            $reader.Close()
            $ms = $sw.ElapsedMilliseconds
            $cols = ($names | ForEach-Object { ConvertTo-Json $_ -Compress }) -join ','
            $parts += '"' + $f.BaseName + '":{"elapsed_ms":' + $ms + ',"columns":[' + $cols + '],"rows":[' + "`n" + ($rows -join ",`n") + "`n]}"
            Write-Host ("{0,-34} {1,6} rows {2,7} ms" -f $f.BaseName, $rows.Count, $ms)
        } catch {
            $m = $_.Exception; while ($m.InnerException) { $m = $m.InnerException }
            Write-Host ("{0,-34} ERROR {1}" -f $f.BaseName, $m.Message) -ForegroundColor Red
            $parts += '"' + $f.BaseName + '":{"error":' + (ConvertTo-Json $m.Message -Compress) + '}'
        }
    }
} finally { $conn.Close() }
$stamp = (Get-Date).ToUniversalTime().ToString('yyyy-MM-ddTHH:mm:ssZ')
$json = "{`"generated_utc`":`"$stamp`",`"source`":`"Power BI Desktop local Analysis Services engine (ADOMD.NET)`",`"queries`":{`n" + ($parts -join ",`n") + "`n}}`n"
$full = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($Out)
[IO.File]::WriteAllText($full, $json, (New-Object Text.UTF8Encoding($false)))
