#Requires -Version 7.3
# Run only against a local clone and a new destination. No remote or configuration writes.
[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$Repository,
    [Parameter(Mandatory)][string]$Python,
    [Parameter(Mandatory)][string]$Destination,
    [ValidatePattern('^[a-zA-Z][a-zA-Z0-9_-]+$')][string]$Tag = 'qr-replay-01',
    [string]$Previous,
    [switch]$PrimaryOnly,
    [switch]$PlanOnly
)
$ErrorActionPreference='Stop'
$PSNativeCommandUseErrorActionPreference=$true
$Repo=(Resolve-Path -LiteralPath $Repository).Path
$Folder=[IO.Path]::GetFullPath($Destination)
$P=(Resolve-Path -LiteralPath $Python).Path
$Distribution = Split-Path -Parent $PSScriptRoot
$Pins=@('9031e3af37857db4cd78c330b57722d0f03885a4','62c42d35bae5956856ecae67f4eb566c18cd4758')
if ($Previous) {
    $Previous=(Resolve-Path -LiteralPath $Previous).Path
    $Pins+='1d5501c38f8ac1cfdad332112dba51587b389874'
}
if (!$PrimaryOnly) { $Pins+='9253e580a9db8fccbd4b1fd1bb369d9631de5c24' }
foreach ($pin in $Pins) { git -C $Repo cat-file -e "$pin^{commit}" }
& $P -B -c "import sys,platform,numpy,scipy,psutil; assert __debug__ and sys.platform=='win32' and platform.machine().upper()=='AMD64' and sys.version_info[:2]==(3,13); assert (numpy.__version__,scipy.__version__,psutil.__version__)==('2.4.6','1.17.1','7.2.2'); print(sys.version)"
if ($PlanOnly) {
    $manifests = foreach ($group in 'plans','sequences','subsets','plans\replay') {
        foreach ($file in Get-ChildItem -LiteralPath (Join-Path $Distribution $group) -File -Filter '*.json') {
            if ($PrimaryOnly -and $file.BaseName -notin ('01-control','02-mesh','04-switch')) { continue }
            $jobs = Get-Content -LiteralPath $file.FullName -Raw | ConvertFrom-Json -AsHashtable
            [pscustomobject]@{Group=$group; Manifest=$file.BaseName; Jobs=$jobs.Count}
        }
    }
    $manifests | Format-Table -AutoSize
    Write-Output "Planned manifest jobs $(($manifests | Measure-Object -Property Jobs -Sum).Sum). Additional diagnostics are separate."
    return
}
& "$PSScriptRoot\new-study.ps1" -Repository $Repo -Python $P -Destination $Folder -Previous $Previous -Tag $Tag

$S = Join-Path $env:QR_ROOT 'scripts'
$Plans = Join-Path $env:QR_ROOT 'plans'
$Lab = Join-Path $env:QR_RAW 'lab\scripts'
$Allocator = Join-Path $env:FIT_EVIDENCE 'benchmarks\ghost-2d-windows-reconstruction\scripts'
$Sequence = Join-Path $env:QR_RAW 'sequence_driver\scripts'
$Ladder = Join-Path $env:QR_RAW 'ladder\scripts'
$P = $env:QR_PYTHON
& "$S\host.ps1"
if ($Previous) { & $P -B "$S\history.py" }
& $P -B "$S\runner.py" "$Plans\01-control.json"
& $P -B "$S\runner.py" "$Plans\02-mesh.json"
& "$S\enable-candidate.ps1"
& $P -B "$S\runner.py" "$Plans\04-switch.json"
& $P -B "$S\identity.py"

if ($PrimaryOnly) {
    & $P -B "$S\post.py" 01-control 02-mesh 04-switch
    Write-Output "Primary results are under $env:QR_ROOT\results"
    return
}

& $P -B "$S\review_kit.py" --repo $Repo
& $P -B "$S\prepare_lab.py"
& $P -B "$S\edge.py"
& $P -B "$S\regression.py"
foreach ($id in '05-coats','06-width','07-orders','08-materials','09-degree','10-frequency') {
    & $P -B "$S\runner.py" "$Plans\$id.json"
}
& $P -B "$Lab\runner.py" "$Plans\11-body.json"
& $P -B "$S\forensic.py"
& $P -B "$S\prefix_probe.py"
& $P -B "$S\witnesses.py"
& $P -B "$S\counterexamples.py"
& $P -B "$S\frequency_check.py"
& $P -B "$S\active_minimum.py"
& $P -B "$S\replicate_small.py"
& $P -B "$S\short_edges.py"
& $P -B "$S\runner.py" "$Plans\31-confirm.json" "$Plans\34-field.json"
& $P -B "$S\row_proof.py"
& $P -B "$S\decimal_row.py"
& $P -B "$S\row_modes.py"
& $P -B "$S\field_balance.py"
& $P -B "$S\compensated.py"
& $P -B "$S\reference_probe.py"
& $P -B "$S\reference_delta.py"
& $P -B "$S\window_probe.py"
& $P -B "$S\confirm_windows.py"
& $P -B "$S\runner.py" "$env:QR_ROOT\subsets\first.json" "$env:QR_ROOT\subsets\windows.json" "$env:QR_ROOT\subsets\material.json" "$env:QR_ROOT\subsets\highorder.json" "$env:QR_ROOT\subsets\field.json" "$env:QR_ROOT\subsets\active.json" "$env:QR_ROOT\subsets\repeat.json" "$env:QR_ROOT\subsets\edges.json"

& $P -B "$Allocator\build_storage.py"
& $P -B "$S\runner.py" "$Plans\00-storage.json"
& $P -B "$S\storage_validation.py"
& $P -B "$S\attempt.py" --pilot
foreach ($id in '03-foil-control','12-foil9','13-foil','14-foil1t','15-refinement') {
    & $P -B "$S\runner.py" "$Plans\$id.json"
}
& $P -B "$Lab\runner.py" "$Plans\16-transfer.json"
& $P -B "$S\tiled.py" 17-circle
& $P -B "$S\runner.py" "$Plans\18-pstress.json" "$Plans\19-contrast.json"
& $P -B "$S\large_order.py"
& $P -B "$S\runner.py" "$Plans\30-ordermain.json"
& $P -B "$S\ladder.py"
& $P -B "$S\tiled.py" 33-coarsen
& $P -B "$S\tile_tests.py"
& $P -B "$S\latency.py" --pilot
& $P -B "$S\mesh_precision.py"
& $P -B "$S\runner.py" "$env:QR_ROOT\subsets\prospective.json"
& $P -B "$S\mesh_neighbors.py"
& $P -B "$S\runner.py" "$Plans\36-neighbors.json"
& $P -B "$S\latency.py"
& $P -B "$S\latency_report.py"
& $P -B "$S\wait_windows.py"
& $P -B "$S\attempt.py" 9 8 10 1 2 3 4 5 6 7
& $P -B "$S\coarse_check.py"
& $P -B "$S\tiled.py" 39-fine
& $P -B "$S\field_balance.py" --coarse
& $P -B "$S\discarded_fields.py" --pilot
& $P -B "$S\discarded_fields.py"
& $P -B "$S\reference_probe.py" --coarse
& $P -B "$S\reference_delta.py" --coarse
& $P -B "$S\window_probe.py" --coarse
& $P -B "$S\tiled.py" coarseWindows
& $P -B "$S\runner.py" "$env:QR_ROOT\subsets\smaller.json"
& $P -B "$S\tiled.py" smallerLadder
& $P -B "$S\boundary.py"
& $P -B "$S\tiled.py" 41-boundary
& $P -B "$S\equilibrium_window.py"
& $P -B "$S\tiled.py" smallerE
& $P -B "$S\window_probe.py" --boundary
& $P -B "$S\tiled.py" boundaryWindows smallerBoundary
& $P -B "$S\physical.py"
& $P -B "$S\physical_tables.py"

foreach ($id in '20-principal','21-coatings','22-heldout') {
    & $P -B "$S\runner.py" "$Plans\$id.json"
}
& $P -B "$Lab\runner.py" "$Plans\23-full.json"
foreach ($id in '24-angles','28-switches','32-issuecost','25-nine','26-high','27-low','29-nineidle') {
    & $P -B "$S\runner.py" "$Plans\$id.json"
}
& $P -B "$S\seed_sampling.py" accuracy
& $P -B "$S\late_sampling.py"
& $P -B "$S\seed_tables.py" --accuracy --late
& $P -B "$S\verify_sampling.py" --preliminary
& $P -B "$S\interaction_lists.py"
& $P -B "$S\airfoil_budget.py"
& $P -B "$S\runner.py" "$Plans\43-airbudget.json"
& $P -B "$S\runner.py" "$env:QR_ROOT\subsets\footprint.json"
& $P -B "$S\air_integrity.py"
& $P -B "$S\sample_windows.py"
& $P -B "$S\sequence.py"
& $P -B "$Sequence\runner.py" "$env:QR_ROOT\sequences\pilot.json"
& $P -B "$S\sequence_results.py" --pilot
& $P -B "$Sequence\runner.py" "$env:QR_ROOT\sequences\whole.json"
& $P -B "$S\sequence_results.py"
& $P -B "$S\series_tables.py"
& $P -B "$S\runner.py" "$Plans\37-ordercost.json"
& $P -B "$Lab\runner.py" "$Plans\38-transfercost.json"
& $P -B "$S\tiled.py" 40-finecost
& $P -B "$S\tiled.py" 42-boundarycost
& $P -B "$S\sweep_watch.py"
& $P -B "$S\repeat_flagged.py"
& $P -B "$S\runner.py" "$Plans\35-retest.json" "$Plans\46-reair.json"
& $P -B "$S\runner.py" "$Plans\45-airfits.json"
& $P -B "$S\additional_sweeps.py"
& $P -B "$Sequence\runner.py" "$env:QR_ROOT\sequences\follow.json"
& $P -B "$S\sequence_results.py" --follow
& $P -B "$S\runner.py" "$Plans\44-airtime.json"
& $P -B "$S\seed_sampling.py" cost
& $P -B "$S\seed_tables.py"
& $P -B "$S\cpu_repeat.py"
& $P -B "$Sequence\runner.py" "$env:QR_ROOT\sequences\one.json"
& $P -B "$S\sequence_results.py" --one
& $P -B "$Sequence\runner.py" "$env:QR_ROOT\sequences\recheck.json"
& $P -B "$S\sequence_results.py" --recheck
& $P -B "$S\series_tables.py"

& $P -B "$S\post.py"
& $P -B "$S\verify_projection.py"
& $P -B "$S\verify_reference.py"
& $P -B "$S\verify_physics.py"
& $P -B "$S\verify_precision.py"
& $P -B "$S\verify_latency.py"
& $P -B "$S\reduce_case.py"
& $P -B "$S\window_scores.py"
& $P -B "$S\platform_data.py"
& $P -B "$S\identity.py"
& $P -B "$S\interactions.py"
& $P -B "$S\transitions.py"
& $P -B "$S\population.py"
& $P -B "$S\limits.py"
& $P -B "$S\thread_pairs.py"
& $P -B "$S\recovery.py"
& $P -B "$S\smallest.py"
& $P -B "$S\bands.py"
& $P -B "$S\foil_response.py"
& $P -B "$S\attempt_tables.py"
& $P -B "$S\paired.py"
& $P -B "$S\air_costs.py"
& $P -B "$S\verify_lists.py" --create
& $P -B "$S\list_ledger.py"
& $P -B "$S\joint.py"
& $P -B "$S\stability.py"
& $P -B "$S\cost_interaction.py"
& $P -B "$S\events.py"
& $P -B "$S\deviations.py"
& $P -B "$S\sweep_context.py"
& $P -B "$S\explorer.py"
& $P -B "$S\rollup.py"
& $P -B "$S\grid_table.py"
& $P -B "$S\boundary_table.py"
& $P -B "$S\trace_checks.py"
& $P -B "$S\verify_short.py"
& $P -B "$S\verify_equilibrium.py"
& $P -B "$S\verify_outputs.py"
& $P -B "$S\verify_sampling.py"
& $P -B "$S\conditional_cost.py"
& $P -B "$S\rebuild_paths.py"
& $P -B "$S\verify_windows.py" --create
& $P -B "$S\threshold_129.py"

Write-Output "Study tables are under $env:QR_ROOT and private captures under $env:QR_RAW"
