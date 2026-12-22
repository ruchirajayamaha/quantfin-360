<#
.SYNOPSIS
  Read-only profile of the model loaded in a running Power BI Desktop instance
  (Stage 07/08 acceptance evidence): per-table row counts, per-column blank counts and
  properties, partition state, relationships with integrity checks and the Date table, queried from Desktop's local Analysis
  Services engine through the ADOMD.NET client that ships with Power BI Desktop.

  Writes JSON (aggregate counts only - no vendor data values) for tests/powerbi to compare
  against data/powerbi/_export_manifest.json.

.EXAMPLE
  .\scripts\profile_powerbi_model.ps1 -Out .\powerbi\evidence\stage07_model_profile.json
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)][string]$Out,
    [string]$PowerBIBin = 'C:\Program Files\Microsoft Power BI Desktop\bin',
    [int]$Port = 0
)
$ErrorActionPreference = 'Stop'
$null = [Reflection.Assembly]::LoadFrom((Join-Path $PowerBIBin 'Microsoft.PowerBI.AdomdClient.dll'))

if ($Port -eq 0) {
    $ws = Join-Path $env:LOCALAPPDATA 'Microsoft\Power BI Desktop\AnalysisServicesWorkspaces'
    $portFiles = Get-ChildItem $ws -Recurse -Filter 'msmdsrv.port.txt' -ErrorAction SilentlyContinue |
        Sort-Object LastWriteTime -Descending
    if (-not $portFiles) { throw 'No running Power BI Desktop engine found (open the project first).' }
    if ($portFiles.Count -gt 1) { Write-Warning "Several Desktop engines found; using the most recent ($($portFiles[0].FullName))." }
    $Port = [int]((Get-Content $portFiles[0].FullName -Raw -Encoding Unicode).Trim())
}

$conn = New-Object Microsoft.AnalysisServices.AdomdClient.AdomdConnection("Data Source=localhost:$Port")
$conn.Open()

function Invoke-Query([string]$text) {
    $cmd = $conn.CreateCommand()
    $cmd.CommandText = $text
    $reader = $cmd.ExecuteReader()
    $rows = @()
    while ($reader.Read()) {
        $row = [ordered]@{}
        for ($i = 0; $i -lt $reader.FieldCount; $i++) {
            $v = $reader.GetValue($i)
            $row[$reader.GetName($i)] = if ($v -is [DBNull]) { $null } else { $v }
        }
        $rows += [pscustomobject]$row
    }
    $reader.Close()
    return $rows
}

# TOM metadata through DMVs (Type: 1 = data column; ExplicitDataType: 2 string, 6 int64, 8 double, 9 dateTime, 11 boolean)
$tables = Invoke-Query 'SELECT [ID], [Name], [IsHidden], [DataCategory] FROM $SYSTEM.TMSCHEMA_TABLES'
$columns = Invoke-Query 'SELECT [ID], [TableID], [ExplicitName], [ExplicitDataType], [Type], [IsHidden], [IsKey], [SummarizeBy], [FormatString], [SortByColumnID] FROM $SYSTEM.TMSCHEMA_COLUMNS'
$partitions = Invoke-Query 'SELECT [TableID], [Name], [State], [Type], [RefreshedTime] FROM $SYSTEM.TMSCHEMA_PARTITIONS'
$relationships = Invoke-Query 'SELECT [ID], [IsActive], [CrossFilteringBehavior], [JoinOnDateBehavior], [FromTableID], [FromColumnID], [FromCardinality], [ToTableID], [ToColumnID], [ToCardinality], [State] FROM $SYSTEM.TMSCHEMA_RELATIONSHIPS'
$measures = Invoke-Query 'SELECT [ID] FROM $SYSTEM.TMSCHEMA_MEASURES'
$expressions = Invoke-Query 'SELECT [Name], [Kind] FROM $SYSTEM.TMSCHEMA_EXPRESSIONS'
$typeName = @{ 2 = 'string'; 6 = 'int64'; 8 = 'double'; 9 = 'dateTime'; 10 = 'decimal'; 11 = 'boolean' }
$summarizeName = @{ 1 = 'default'; 2 = 'none'; 3 = 'sum'; 4 = 'min'; 5 = 'max'; 6 = 'count'; 7 = 'average'; 8 = 'distinctCount' }
$tableName = @{}; foreach ($x in $tables) { $tableName[$x.ID] = $x.Name }
$columnName = @{}; foreach ($x in $columns) { $columnName[$x.ID] = $x.ExplicitName }
function Q([string]$table, [string]$column) { "'" + $table.Replace("'", "''") + "'[" + $column.Replace(']', ']]') + "]" }

$profile = [ordered]@{
    generated_utc   = (Get-Date).ToUniversalTime().ToString('yyyy-MM-ddTHH:mm:ssZ')
    source          = 'Power BI Desktop local Analysis Services engine (ADOMD.NET)'
    relationships   = @($relationships).Count
    measures        = @($measures).Count
    relationship_details = @()
    date_tables     = @($tables | Where-Object { $_.DataCategory -eq 'Time' } | ForEach-Object { $_.Name })
    expressions     = @($expressions | ForEach-Object { $_.Name } | Sort-Object)
    tables          = [ordered]@{}
}

foreach ($t in ($tables | Sort-Object Name)) {
    if ($t.Name -like 'DateTableTemplate*' -or $t.Name -like 'LocalDateTable*') { continue }
    $cols = @($columns | Where-Object { $_.TableID -eq $t.ID -and $_.Type -eq 1 })
    $q = "'" + $t.Name.Replace("'", "''") + "'"
    $parts = @("""Rows"", COUNTROWS($q)")
    $i = 0
    foreach ($c in $cols) {
        $parts += """c$i"", COUNTBLANK($q[" + $c.ExplicitName.Replace(']', ']]') + "])"
        $i++
    }
    $r = (Invoke-Query ("EVALUATE ROW(" + ($parts -join ', ') + ")"))[0]
    $colInfo = [ordered]@{}
    $i = 0
    foreach ($c in $cols) {
        $colInfo[$c.ExplicitName] = [ordered]@{
            data_type    = $typeName[[int]$c.ExplicitDataType]
            blanks       = [int64]$r."[c$i]"
            hidden       = [bool]$c.IsHidden
            is_key       = [bool]$c.IsKey
            summarize_by = $summarizeName[[int]$c.SummarizeBy]
            format       = $c.FormatString
            sort_by      = if ($c.SortByColumnID) { $columnName[$c.SortByColumnID] } else { $null }
        }
        $i++
    }
    $p = @($partitions | Where-Object { $_.TableID -eq $t.ID })
    $profile.tables[$t.Name] = [ordered]@{
        rows            = [int64]$r.'[Rows]'
        partition_state = @($p | ForEach-Object { [int]$_.State })   # 1 = Ready
        refreshed_utc   = @($p | ForEach-Object { ([datetime]$_.RefreshedTime).ToString('yyyy-MM-ddTHH:mm:ss') })
        columns         = $colInfo
    }
}
# Relationship integrity with DAX queries (query-time checks only; nothing is added to the model):
# key uniqueness and blanks on the one side, blank keys and unmatched rows on the many side.
foreach ($rel in $relationships) {
    $ft = $tableName[$rel.FromTableID]; $fc = $columnName[$rel.FromColumnID]
    $tt = $tableName[$rel.ToTableID];   $tc = $columnName[$rel.ToColumnID]
    $fq = "'" + $ft.Replace("'", "''") + "'"; $tq = "'" + $tt.Replace("'", "''") + "'"
    $dax = "EVALUATE ROW(""FromRows"", COUNTROWS($fq), ""FromBlankKeys"", COUNTBLANK($(Q $ft $fc)), " +
           """Matched"", COUNTROWS(FILTER($fq, NOT ISBLANK(RELATED($(Q $tt $tc))))), " +
           """Unmatched"", COUNTROWS(FILTER($fq, ISBLANK(RELATED($(Q $tt $tc))))), " +
           """ToRows"", COUNTROWS($tq), ""ToDistinct"", DISTINCTCOUNTNOBLANK($(Q $tt $tc)), ""ToBlankKeys"", COUNTBLANK($(Q $tt $tc)))"
    $r = (Invoke-Query $dax)[0]
    $profile.relationship_details += [ordered]@{
        from = "$ft[$fc]"; to = "$tt[$tc]"
        active = [bool]$rel.IsActive
        cross_filter = @{ 1 = 'single'; 2 = 'both'; 3 = 'automatic' }[[int]$rel.CrossFilteringBehavior]
        from_cardinality = @{ 1 = 'one'; 2 = 'many' }[[int]$rel.FromCardinality]
        to_cardinality = @{ 1 = 'one'; 2 = 'many' }[[int]$rel.ToCardinality]
        state = [int]$rel.State
        from_rows = [int64]$r.'[FromRows]'; from_blank_keys = [int64]$r.'[FromBlankKeys]'; unmatched_rows = [int64]$r.'[Unmatched]'; matched_rows = [int64]$r.'[Matched]'
        to_rows = [int64]$r.'[ToRows]'; to_distinct_keys = [int64]$r.'[ToDistinct]'; to_blank_keys = [int64]$r.'[ToBlankKeys]'
    }
}
foreach ($d in $profile.date_tables) {
    $dq = "'" + $d.Replace("'", "''") + "'"
    $keyCol = ($columns | Where-Object { $tableName[$_.TableID] -eq $d -and $_.IsKey }).ExplicitName
    $r = (Invoke-Query ("EVALUATE ROW(""Rows"", COUNTROWS($dq), ""Distinct"", DISTINCTCOUNTNOBLANK($(Q $d $keyCol)), " +
        """First"", FORMAT(MIN($(Q $d $keyCol)), ""yyyy-mm-dd""), ""Last"", FORMAT(MAX($(Q $d $keyCol)), ""yyyy-mm-dd""), " +
        """Span"", DATEDIFF(MIN($(Q $d $keyCol)), MAX($(Q $d $keyCol)), DAY) + 1)"))[0]
    $profile["date_table_check"] = [ordered]@{ table = $d; key = $keyCol; rows = [int64]$r.'[Rows]'; distinct = [int64]$r.'[Distinct]'
        first = $r.'[First]'; last = $r.'[Last]'; calendar_days = [int64]$r.'[Span]' }
}
# Filter propagation: slicing a fact by a dimension attribute must split its rows correctly.
if (@($relationships).Count -gt 0) {
    $profile["filter_propagation"] = [ordered]@{}
    foreach ($pair in @(@('Series', 'Series Type', 'Returns'), @('Asset', 'Ticker', 'Prices'), @('Date', 'Is Reporting Period', 'Returns'),
                        @('Factor', 'Factor Code', 'Factor Returns'), @('Analysis Window', 'Window Code', 'Correlation Matrix'))) {
        $res = [ordered]@{}
        foreach ($row in (Invoke-Query "EVALUATE SUMMARIZECOLUMNS($(Q $pair[0] $pair[1]), ""n"", COUNTROWS('$($pair[2])'))")) {
            $vals = @($row.PSObject.Properties | ForEach-Object { $_.Value }); $res["$($vals[0])"] = [int64]$vals[1]
        }
        $profile.filter_propagation["$($pair[2]) by $($pair[0])[$($pair[1])]"] = $res
    }
}
$conn.Close()

$dir = Split-Path -Parent $Out
if ($dir -and -not (Test-Path $dir)) { New-Item -ItemType Directory -Force $dir | Out-Null }
$json = $profile | ConvertTo-Json -Depth 8
[IO.File]::WriteAllText((Join-Path (Resolve-Path $dir) (Split-Path -Leaf $Out)), $json, (New-Object Text.UTF8Encoding($false)))
Write-Host "Profiled $($profile.tables.Count) tables, $($profile.relationships) relationships, $($profile.measures) measures -> $Out"
foreach ($k in $profile.tables.Keys) { Write-Host ("  {0,-32} {1,8} rows  state {2}" -f $k, $profile.tables[$k].rows, ($profile.tables[$k].partition_state -join ',')) }
