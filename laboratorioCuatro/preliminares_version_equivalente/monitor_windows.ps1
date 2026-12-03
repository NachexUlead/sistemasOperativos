param(
    [int]$Seconds = 120,
    [int]$IntervalSeconds = 1,
    [int]$TargetProcessId = 0,
    [string]$Output = '.\metricas_windows.csv'
)

$ErrorActionPreference = 'Stop'
if ($Seconds -le 0 -or $IntervalSeconds -le 0) { throw 'Duración e intervalo deben ser positivos.' }
if (Test-Path -LiteralPath $Output) { throw 'El archivo de salida ya existe. Elija otro nombre.' }
$end = (Get-Date).AddSeconds($Seconds)
while ((Get-Date) -lt $end) {
    $memory = Get-CimInstance Win32_PerfFormattedData_PerfOS_Memory
    $pageFile = Get-CimInstance Win32_PerfFormattedData_PerfOS_PagingFile |
        Where-Object Name -eq '_Total'
    $processes = Get-CimInstance Win32_PerfFormattedData_PerfProc_Process |
        Where-Object { $_.IDProcess -gt 0 -and $_.Name -ne '_Total' }
    if ($TargetProcessId -gt 0) {
        $processes = $processes | Where-Object IDProcess -eq $TargetProcessId
    } else {
        $processes = $processes | Where-Object Name -Like 'python*'
    }
    if (-not $processes) { $processes = @($null) }
    foreach ($process in $processes) {
        [pscustomobject]@{
            Timestamp = (Get-Date).ToString('o')
            PID = $process.IDProcess
            ProcessName = $process.Name
            AvailableMBytes = $memory.AvailableMBytes
            CommittedBytes = $memory.CommittedBytes
            CommitLimit = $memory.CommitLimit
            PagesInputPersec = $memory.PagesInputPersec
            PagesOutputPersec = $memory.PagesOutputPersec
            PageFaultsPersec = $memory.PageFaultsPersec
            PageFilePercentUsage = $pageFile.PercentUsage
            WorkingSetBytes = $process.WorkingSet
            WorkingSetPrivateBytes = $process.WorkingSetPrivate
            PrivateBytes = $process.PrivateBytes
            VirtualBytes = $process.VirtualBytes
            CPUPercent = $process.PercentProcessorTime
        } | Export-Csv -LiteralPath $Output -NoTypeInformation -Append -Encoding UTF8
    }
    Start-Sleep -Seconds $IntervalSeconds
}
Write-Host "Mediciones guardadas en $Output"
