# Windows 11 and PowerShell 7. Read-only system metadata without account or device names.
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true
$ResultsPath = Join-Path (Split-Path $PSScriptRoot -Parent) 'results'
New-Item -ItemType Directory -Path $ResultsPath -Force | Out-Null
$HostPath = Join-Path $ResultsPath 'host.json'
if (Test-Path -LiteralPath $HostPath) {
    throw 'Keep the original host record. Use a fresh reproduction directory.'
}
[ordered]@{
    Time = (Get-Date).ToString('o')
    CPU = Get-CimInstance Win32_Processor | Select-Object Name,NumberOfCores,NumberOfLogicalProcessors
    OS = Get-CimInstance Win32_OperatingSystem | Select-Object Caption,Version,TotalVisibleMemorySize,FreePhysicalMemory
    InstalledBytes = (Get-CimInstance Win32_PhysicalMemory | Measure-Object -Property Capacity -Sum).Sum
    Build = Get-ItemProperty 'HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion' |
        Select-Object DisplayVersion,CurrentBuild,UBR
    Scheme = (powercfg.exe /getactivescheme).Trim()
} | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath $HostPath -Encoding utf8NoBOM
