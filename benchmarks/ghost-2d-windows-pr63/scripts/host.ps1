# Windows PowerShell 5.1 or PowerShell 7. Write only the selected hardware and OS fields.
$ErrorActionPreference = 'Stop'
if (-not $env:BENCH_OUTPUT) { throw 'Set BENCH_OUTPUT to a private results directory.' }
$cpu = Get-CimInstance Win32_Processor | Select-Object Name,NumberOfCores,NumberOfLogicalProcessors
$os = Get-CimInstance Win32_OperatingSystem | Select-Object Caption,Version,TotalVisibleMemorySize,FreePhysicalMemory
$ram = (Get-CimInstance Win32_PhysicalMemory | Measure-Object -Property Capacity -Sum).Sum
$build = Get-ItemProperty 'HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion' |
    Select-Object DisplayVersion,CurrentBuild,UBR
[ordered]@{
    Time = Get-Date -Format o
    CPU = $cpu
    OS = $os
    InstalledBytes = $ram
    Build = $build
    Scheme = powercfg /GETACTIVESCHEME
} | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $env:BENCH_OUTPUT 'host.json') -Encoding utf8
