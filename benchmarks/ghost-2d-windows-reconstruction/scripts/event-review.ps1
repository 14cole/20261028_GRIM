# Original host only. Read existing records without enabling providers or changing policy.
# Supply the directory where the Phase 1 B2 trace was originally generated.
param(
    [Parameter(Mandatory=$true)][string]$TraceDirectory,
    [Parameter(Mandatory=$true)][datetimeoffset]$Until
)
$ErrorActionPreference = 'Stop'
$root = [IO.Path]::GetPathRoot((Resolve-Path -LiteralPath $TraceDirectory).Path).TrimEnd('\')
$start = [datetimeoffset]'2026-12-15T01:00:35Z'
$stop = [datetimeoffset]'2026-12-15T01:01:50Z'
$filters = @{StartTime=$start.LocalDateTime; EndTime=$stop.LocalDateTime}
function Read-FilteredEvent {
    param([hashtable]$Spec)
    try {
        Get-WinEvent -FilterHashtable $Spec
    } catch {
        if ($_.FullyQualifiedErrorId -notlike 'NoMatchingEventsFound*') { throw }
    }
}
$vs = @(Read-FilteredEvent ($filters + @{LogName='Application'; ProviderName='VSS'; Id=8231}))
$snap = @(Read-FilteredEvent ($filters + @{LogName='System'; ProviderName='Volsnap'; Id=25}))
if ($vs.Count -ne 1 -or $snap.Count -ne 1) { throw 'Historical events missing or ambiguous' }
$fields = ([xml]$snap[0].ToXml()).Event.EventData.Data
$volume = ($fields | Where-Object { $_.Name -eq 'VolumeName' }).'#text'
$channels = @(
    'System',
    'Microsoft-Windows-StorPort/Operational',
    'Microsoft-Windows-Storage-ClassPnP/Operational',
    'Microsoft-Windows-Kernel-Processor-Power/Diagnostic',
    'Microsoft-Windows-Storage-Storport/Operational',
    'Microsoft-Windows-Diagnostics-Performance/Operational',
    'Microsoft-Windows-Ntfs/Operational',
    'Microsoft-Windows-DiskDiagnostic/Operational'
)
$related = foreach ($log in $channels) {
    $info = Get-WinEvent -ListLog $log -ErrorAction SilentlyContinue
    if (!$info -or !$info.IsEnabled) {
        [pscustomobject]@{channel=$log; status='unavailable'; event_ids=$null}
        continue
    }
    $ids = @(Read-FilteredEvent ($filters + @{LogName=$log}) | Where-Object {
        $log -ne 'System' -or $_.ProviderName -match 'stor|ntfs|disk|volsnap|kernel|power|WHEA|volmgr|driver'
    } | ForEach-Object { $_.Id })
    [pscustomobject]@{channel=$log; status='queried'; event_ids=$ids}
}
function Measure-SnapshotWindow {
    param([datetimeoffset]$Begin,[datetimeoffset]$End)
    $records = @(& "$PSScriptRoot/event-window.ps1" -From $Begin -Until $End | ConvertFrom-Csv)
    [pscustomobject]@{
        start_utc=$Begin.UtcDateTime.ToString('o')
        end_utc=$End.UtcDateTime.ToString('o')
        snapshot_starts=@($records | Where-Object category -eq 'snapshot_start').Count
        volsnap_25=@($records | Where-Object event -eq '25').Count
        storage_timeouts=@($records | Where-Object category -eq 'shadow_storage_timeout').Count
        shadow_dismount_records=@($records | Where-Object category -like 'shadow_dismount_*').Count
    }
}
$end1=[datetimeoffset]'2026-12-15T01:11:29Z'
[pscustomobject]@{
    begin_utc=$start.UtcDateTime.ToString('o')
    end_utc=$stop.UtcDateTime.ToString('o')
    snapshot_initiated=($vs[0].Message -match 'Snapshot creation initiated')
    storage_timeout=($snap[0].Message -match 'storage could not grow in time')
    timeout_matches_trace_volume=($volume -eq $root)
    channels=$related
    seven_days_ending_phase1=(Measure-SnapshotWindow $end1.AddDays(-7) $end1)
    phase2=(Measure-SnapshotWindow ([datetimeoffset]'2026-12-15T02:15:17Z') $Until)
} | ConvertTo-Json -Depth 6
