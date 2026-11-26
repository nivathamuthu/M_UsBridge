<#
check_powerbi_measures.ps1 - compare the DAX measures INSIDE the open Power BI Desktop file
with the pandas reference values in validation.csv.

How it works
  1. Power BI Desktop must be open with dashboard.pbip / dashboard.pbix loaded and the data refreshed.
  2. The script finds the local Analysis Services engine that Power BI Desktop started
     (msmdsrv.exe) and sends read-only DAX queries (EVALUATE ...) to it.
  3. Every measure is evaluated for the whole data set and for each bridge type, scope and
     customer type, and compared with the matching row of validation.csv.
  4. Results go to powerbi_validation_results.csv. The script exits with code 1 if any row differs.

It only reads from the model. It changes nothing in Power BI or in the project files.
Run:  powershell -ExecutionPolicy Bypass -File check_powerbi_measures.ps1
#>

$ErrorActionPreference = "Stop"
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$tolerance = 0.0006   # validation.csv keeps 3-4 decimals

# --- 1. find Power BI Desktop's local engine ------------------------------------------------
$pbi = Get-Process PBIDesktop -ErrorAction SilentlyContinue | Select-Object -First 1
if (-not $pbi) { throw "Power BI Desktop is not running. Open dashboard.pbip (or dashboard.pbix) first." }
$engine = Get-CimInstance Win32_Process -Filter "Name = 'msmdsrv.exe'" |
    Where-Object { $_.ParentProcessId -eq $pbi.Id } | Select-Object -First 1
if (-not $engine) { throw "Could not find the msmdsrv.exe engine started by Power BI Desktop." }
$port = (Get-NetTCPConnection -OwningProcess $engine.ProcessId -State Listen | Select-Object -First 1).LocalPort
$script:binDir = Split-Path -Parent $pbi.Path
# The query client ships inside the Power BI Desktop install. It needs its sibling DLLs from the same folder.
[AppDomain]::CurrentDomain.add_AssemblyResolve([ResolveEventHandler]{
    param($sender, $e)
    $dll = Join-Path $script:binDir (($e.Name -split ",")[0] + ".dll")
    if (Test-Path $dll) { return [Reflection.Assembly]::LoadFrom($dll) }
    return $null
})
[void][Reflection.Assembly]::LoadFrom((Join-Path $script:binDir "Microsoft.PowerBI.AdomdClient.dll"))
$conn = New-Object Microsoft.AnalysisServices.AdomdClient.AdomdConnection("Data Source=localhost:$port")
$conn.Open()
"Connected to the Power BI Desktop engine on port $port."

function Invoke-Dax([string]$query) {
    $cmd = $conn.CreateCommand()
    $cmd.CommandText = $query
    $reader = $cmd.ExecuteReader()
    $rows = @()
    while ($reader.Read()) {
        $row = [ordered]@{}
        for ($i = 0; $i -lt $reader.FieldCount; $i++) {
            $name = $reader.GetName($i)
            # column names arrive as Projects[bridge_type]; measure names as [On-Time %]
            if ($name -match '^[^\[]+\[(.+)\]$') { $name = $matches[1] } else { $name = $name -replace '^\[|\]$', '' }
            $row[$name] = if ($reader.IsDBNull($i)) { $null } else { $reader.GetValue($i) }
        }
        $rows += [pscustomobject]$row
    }
    $reader.Close()
    return $rows
}

# --- 2. measure -> validation.csv metric ------------------------------------------------------
# scale 100: validation.csv stores percentages as 5.98 (not 0.0598)
$map = @(
    @{ Measure = "On-Time %";                                 Metric = "on_time_pct";                Method = "sum/sum";          Scale = 100 },
    @{ Measure = "Hours Variance %";                          Metric = "hours_var_pct";              Method = "sum/sum";          Scale = 100 },
    @{ Measure = "Weight Variance %";                         Metric = "weight_var_pct";             Method = "sum/sum";          Scale = 100 },
    @{ Measure = "Fabrication Hours per Ton";                 Metric = "hours_per_ton";              Method = "sum/sum";          Scale = 1 },
    @{ Measure = "NCR Count";                                 Metric = "ncrs_total";                 Method = "sum";              Scale = 1 },
    @{ Measure = "NCRs per Project";                          Metric = "ncrs_per_project";           Method = "sum/sum";          Scale = 1 },
    @{ Measure = "Avg Days Late (late shipments only)";       Metric = "avg_days_late";              Method = "HEADLINE*";        Scale = 1 },
    @{ Measure = "Avg Days Late (all projects, on time = 0)"; Metric = "avg_days_late_all_projects"; Method = "SECONDARY*";       Scale = 1 },
    @{ Measure = "Project Count";                             Metric = "n_projects";                 Method = "count";            Scale = 1 },
    @{ Measure = "Late Shipments Count";                      Metric = "late_shipments";             Method = "count";            Scale = 1 },
    @{ Measure = "On-Time Count";                             Metric = "on_time_count";              Method = "count";            Scale = 1 },
    @{ Measure = "Contract USD on Late Shipments";            Metric = "contract_usd_on_late";       Method = "sum";              Scale = 1 },
    @{ Measure = "Hours Variance % (simple avg)";             Metric = "hours_var_pct";              Method = "simple average";   Scale = 100 },
    @{ Measure = "Weight Variance % (simple avg)";            Metric = "weight_var_pct";             Method = "simple average";   Scale = 100 },
    @{ Measure = "Fabrication Hours per Ton (simple avg)";    Metric = "hours_per_ton";              Method = "simple average";   Scale = 1 }
)
$measureArgs = ($map | ForEach-Object { '"' + $_.Measure + '", [' + $_.Measure + ']' }) -join ", "

$reference = Import-Csv (Join-Path $here "validation.csv")
$results = New-Object System.Collections.Generic.List[object]

function Add-Result($level, $group, $m, $pbiValue) {
    $ref = $reference | Where-Object {
        $_.level -eq $level -and $_.group -eq $group -and $_.metric -eq $m.Metric -and $_.method -like $m.Method
    } | Select-Object -First 1
    $refValue = $null
    if ($ref -and $ref.value -ne "") { $refValue = [double]$ref.value }
    $pbiScaled = $null
    if ($null -ne $pbiValue) { $pbiScaled = [double]$pbiValue * $m.Scale }
    if ($null -eq $ref) { $status = "NO REFERENCE ROW" }
    elseif ($null -eq $refValue -and $null -eq $pbiScaled) { $status = "OK (both blank)" }
    elseif ($null -eq $refValue -or $null -eq $pbiScaled) { $status = "DIFFERENT (one blank)" }
    elseif ([math]::Abs($refValue - $pbiScaled) -le $tolerance) { $status = "OK" }
    else { $status = "DIFFERENT" }
    $results.Add([pscustomobject]@{
        level = $level; group = $group; measure = $m.Measure; validation_metric = $m.Metric
        validation_method = if ($ref) { $ref.method } else { "" }
        powerbi_value = $pbiScaled; validation_value = $refValue; status = $status })
}

# --- 3. whole data set ---------------------------------------------------------------------------
$all = Invoke-Dax "EVALUATE ROW($measureArgs)"
foreach ($m in $map) { Add-Result "all" "All projects" $m $all[0].($m.Measure) }

# --- 4. each group level -----------------------------------------------------------------------------
foreach ($level in @("bridge_type", "scope", "customer_type")) {
    $rows = Invoke-Dax "EVALUATE SUMMARIZECOLUMNS(Projects[$level], $measureArgs)"
    foreach ($row in $rows) {
        $group = $row.$level
        foreach ($m in $map) { Add-Result $level $group $m $row.($m.Measure) }
    }
}
# --- 4b. each project (the by-project charts and the late-project table) ----------------------------
# At project level the measures return that single project's value, which validation.csv stores
# with a method text that starts with "per project".
$projectMap = @(
    @{ Measure = "On-Time %";                                 Metric = "on_time";           Method = "per project*"; Scale = 1 },
    @{ Measure = "Avg Days Late (all projects, on time = 0)"; Metric = "days_late";         Method = "per project*"; Scale = 1 },
    @{ Measure = "Hours Variance %";                          Metric = "hours_var_pct";     Method = "per project*"; Scale = 100 },
    @{ Measure = "Weight Variance %";                         Metric = "weight_var_pct";    Method = "per project*"; Scale = 100 },
    @{ Measure = "Fabrication Hours per Ton";                 Metric = "hours_per_ton";     Method = "per project*"; Scale = 1 },
    @{ Measure = "NCR Count";                                 Metric = "ncrs";              Method = "per project*"; Scale = 1 },
    @{ Measure = "Contract USD on Late Shipments";            Metric = "late_contract_usd"; Method = "per project*"; Scale = 1 }
)
$projectArgs = ($projectMap | ForEach-Object { '"' + $_.Measure + '", [' + $_.Measure + ']' }) -join ", "
foreach ($row in (Invoke-Dax "EVALUATE SUMMARIZECOLUMNS(Projects[project], $projectArgs)")) {
    foreach ($m in $projectMap) { Add-Result "project" $row.project $m $row.($m.Measure) }
}

# Calculated columns: ship_status must agree with days_late and with on_time in validation.csv.
$statusRows = Invoke-Dax "EVALUATE SUMMARIZECOLUMNS(Projects[project], Projects[ship_status], Projects[days_late])"
foreach ($row in $statusRows) {
    $ref = $reference | Where-Object { $_.level -eq "project" -and $_.group -eq $row.project -and $_.metric -eq "on_time" } | Select-Object -First 1
    $refDays = $reference | Where-Object { $_.level -eq "project" -and $_.group -eq $row.project -and $_.metric -eq "days_late" } | Select-Object -First 1
    $okStatus = (($row.ship_status -eq "Late") -eq ([double]$ref.value -eq 0)) -and ([double]$row.days_late -eq [double]$refDays.value)
    $results.Add([pscustomobject]@{
        level = "project"; group = $row.project; measure = "ship_status / days_late columns"
        validation_metric = "on_time + days_late"; validation_method = "status=$($row.ship_status), days_late=$($row.days_late)"
        powerbi_value = $row.days_late; validation_value = [double]$refDays.value
        status = $(if ($okStatus) { "OK" } else { "DIFFERENT" }) })
}

# --- 4c. data load and display measures, checked against data.csv itself (not validation.csv) ------
$data = Import-Csv (Join-Path $here "data.csv")
function Add-Check($group, $measure, $expected, $actual) {
    $ok = ($null -ne $actual) -and ([math]::Abs([double]$expected - [double]$actual) -le 0.000001)
    $results.Add([pscustomobject]@{
        level = "data.csv"; group = $group; measure = $measure; validation_metric = "computed from data.csv"
        validation_method = ""; powerbi_value = $actual; validation_value = $expected
        status = $(if ($ok) { "OK" } else { "DIFFERENT" }) })
}
function Sum-Col($name) { ($data | ForEach-Object { [double]$_.$name } | Measure-Object -Sum).Sum }

# data load: row count, distinct projects, "None" kept as text in deck, 17 source columns
$load = (Invoke-Dax 'EVALUATE ROW("rows", COUNTROWS(Projects), "distinct", DISTINCTCOUNT(Projects[project]), "deck_none", COUNTROWS(FILTER(Projects, Projects[deck] = "None")), "deck_blank", COUNTROWS(FILTER(Projects, ISBLANK(Projects[deck]))))')[0]
Add-Check "data load" "Rows in table Projects" $data.Count $load.rows
Add-Check "data load" "Distinct projects" $data.Count $load.distinct
Add-Check "data load" "deck = text 'None' (not missing)" @($data | Where-Object { $_.deck -eq "None" }).Count $load.deck_none
Add-Check "data load" "deck blank (must be 0)" 0 $(if ($null -eq $load.deck_blank) { 0 } else { $load.deck_blank })
$colCount = @(Invoke-Dax 'EVALUATE SELECTCOLUMNS(FILTER(INFO.COLUMNS(), [TableID] = MAXX(FILTER(INFO.TABLES(), [Name] = "Projects"), [ID]) && [Type] = 1), "c", [ExplicitName])').Count
Add-Check "data load" "Source columns (type = data)" ($data[0].PSObject.Properties.Name.Count) $colCount

# totals and the thousand-scaled display measures
$late = $data | Where-Object { [datetime]$_.actual_ship -gt [datetime]$_.promised_ship }
$lateUsd = ($late | ForEach-Object { [double]$_.contract_usd } | Measure-Object -Sum).Sum
$totalUsd = Sum-Col "contract_usd"
$expected = [ordered]@{
    "Estimated Hours"                           = Sum-Col "est_hours"
    "Actual Hours"                              = Sum-Col "actual_hours"
    "Estimated Weight (thousand lb)"            = (Sum-Col "est_weight_lb") / 1000
    "Actual Weight (thousand lb)"               = (Sum-Col "actual_weight_lb") / 1000
    "Actual Tons"                               = (Sum-Col "actual_weight_lb") / 2000
    "Total Contract USD"                        = $totalUsd
    "Total Contract USD (thousand)"             = $totalUsd / 1000
    "Contract USD on Late Shipments (thousand)" = $lateUsd / 1000
    "Late Contract Share"                       = $lateUsd / $totalUsd
}
$expArgs = ($expected.Keys | ForEach-Object { '"' + $_ + '", [' + $_ + ']' }) -join ", "
$tot = (Invoke-Dax "EVALUATE ROW($expArgs)")[0]
foreach ($k in $expected.Keys) { Add-Check "totals" $k $expected[$k] $tot.$k }
$conn.Close()

# --- 5. report ------------------------------------------------------------------------------------------------
$outFile = Join-Path $here "powerbi_validation_results.csv"
$results | Export-Csv $outFile -NoTypeInformation -Encoding UTF8
$bad = @($results | Where-Object { $_.status -notlike "OK*" })
"Checked $($results.Count) values (whole data set, bridge type, scope, customer type, each project, data load, totals)."
"OK: $($results.Count - $bad.Count)   Not OK: $($bad.Count)"
if ($bad.Count) { $bad | Format-Table level, group, measure, powerbi_value, validation_value, status -AutoSize | Out-String -Width 220; exit 1 }
"Results written to $outFile"
