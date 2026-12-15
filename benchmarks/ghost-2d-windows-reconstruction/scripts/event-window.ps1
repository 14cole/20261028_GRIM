# Read-only, event allowlist only. Does not output event messages, paths, device IDs or hostnames.
param([datetimeoffset]$From = [datetimeoffset]'2026-12-14T17:44:12-07:00',
      [datetimeoffset]$Until = [datetimeoffset]'2026-12-14T18:11:29-07:00')
$ErrorActionPreference = 'Stop'
$specs = @(
    @{LogName='Application'; ProviderName='VSS'; Id=8231},
    @{LogName='System'; ProviderName='Volsnap'; Id=25},
    @{LogName='Microsoft-Windows-Ntfs/Operational'; ProviderName='Microsoft-Windows-Ntfs'; Id=@(300,303)}
)
$events = foreach ($spec in $specs) {
    $spec.StartTime=$From.LocalDateTime
    $spec.EndTime=$Until.LocalDateTime
    try {
        $entries=Get-WinEvent -FilterHashtable $spec
    } catch {
        if ($_.FullyQualifiedErrorId -like 'NoMatchingEventsFound*') { continue }
        throw
    }
    foreach ($entry in $entries) {
        if ($entry.Id -in 300,303 -and $entry.Message -notmatch 'HarddiskVolumeShadowCopy') { continue }
        $category = switch ($entry.Id) {
            8231 { 'snapshot_start' }
            25 { if ($entry.Message -match 'storage could not grow in time') {'shadow_storage_timeout'} else {'volsnap_25'} }
            300 { 'shadow_dismount_start' }
            303 { 'shadow_dismount_finish' }
        }
        [pscustomobject]@{time=$entry.TimeCreated.ToUniversalTime().ToString("o");provider=$entry.ProviderName;event=$entry.Id;category=$category}
    }
}
$events | Sort-Object time | ConvertTo-Csv -NoTypeInformation
