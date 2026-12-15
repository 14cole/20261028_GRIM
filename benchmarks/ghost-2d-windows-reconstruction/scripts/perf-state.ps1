# An instantaneous, host-wide sample. Does not set the power plan or CPU policy.
[pscustomobject]@{
    utc=[DateTimeOffset]::UtcNow.ToString("o")
    processor=Get-CimInstance -ClassName Win32_PerfFormattedData_Counters_ProcessorInformation -Filter "Name='_Total'" -ErrorAction Stop | Select-Object PercentofMaximumFrequency, PercentProcessorPerformance, PercentProcessorTime, PercentPrivilegedTime, ProcessorFrequency, PercentProcessorUtility, PercentPerformanceLimit, PerformanceLimitFlags
    scheduler=Get-CimInstance -ClassName Win32_PerfFormattedData_PerfOS_System -ErrorAction Stop | Select-Object ProcessorQueueLength, ContextSwitchesPersec
} | ConvertTo-Json -Compress
