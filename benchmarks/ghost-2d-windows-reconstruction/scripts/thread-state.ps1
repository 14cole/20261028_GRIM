# Read only the selected solver process. The parent provides $MeasuredId.
$ErrorActionPreference = 'Stop'
$target = [Diagnostics.Process]::GetProcessById([int]$MeasuredId)
$records = [Collections.Generic.List[string]]::new()
$frequency = [Diagnostics.Stopwatch]::Frequency
try {
    while (-not $target.HasExited) {
        $a = [Diagnostics.Stopwatch]::GetTimestamp()
        $target.Refresh()
        try {
            $threads = foreach ($thread in $target.Threads) {
                $state = $thread.ThreadState.ToString()
                $wait = if ($state -eq 'Wait') { $thread.WaitReason.ToString() } else { '-' }
                '{0},{1},{2}' -f $thread.Id,$state,$wait
            }
        } catch {
            if ($target.HasExited) { break }
            throw
        }
        $z = [Diagnostics.Stopwatch]::GetTimestamp()
        if ($threads) {
            $records.Add(('{0} {1} {2} {3}' -f $a,$z,$frequency,($threads -join ' ')))
        }
        Start-Sleep -Milliseconds 150
    }
} finally {
    $target.Dispose()
}
# Avoid writing the trace while the measured process could be waiting on disk.
[Console]::Out.WriteLine(($records -join [Environment]::NewLine))
