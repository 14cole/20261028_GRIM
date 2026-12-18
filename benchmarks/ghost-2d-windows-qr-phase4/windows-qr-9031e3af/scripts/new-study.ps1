# Run in PowerShell 7.3 or later from an extracted, verified evidence package.
# This helper is intentionally limited to NEW local folders and detached Git worktrees.
[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$Repository,
    [Parameter(Mandatory)][string]$Python,
    [Parameter(Mandatory)][string]$Destination,
    [string]$Previous,
    [ValidatePattern('^[a-zA-Z][a-zA-Z0-9_-]+$')][string]$Tag = 'p4-replay'
)
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true
$GitRoot = (Resolve-Path -LiteralPath $Repository).Path
$env:QR_PYTHON = (Resolve-Path -LiteralPath $Python).Path
$Distribution = Split-Path -Parent $PSScriptRoot
$Target = [IO.Path]::GetFullPath($Destination)
if (Test-Path -LiteralPath $Target) { throw 'Choose a new study directory.' }
$Current = '9031e3af37857db4cd78c330b57722d0f03885a4'
$Old = '1d5501c38f8ac1cfdad332112dba51587b389874'
$Evidence = '62c42d35bae5956856ecae67f4eb566c18cd4758'
$Trees = Join-Path $HOME '.codex\worktrees'
$Paths = [ordered]@{ QR_BASE='base'; QR_PATCH='qr'; FIT_EVIDENCE='inputs' }
if ($Previous) {
    $env:QR_PREVIOUS=(Resolve-Path -LiteralPath $Previous).Path
    $Paths.QR_ORIGINAL='old-a'
    $Paths.QR_ORIG_B='old-b'
}
foreach ($k in $Paths.Keys) {
    $Tree = Join-Path $Trees "$Tag-$($Paths[$k])\20261028_GRIM"
    if (Test-Path -LiteralPath $Tree) { throw "Already present $Tree" }
    [Environment]::SetEnvironmentVariable($k,$Tree,'Process')
}
$env:PYTHONUTF8='1'
$env:PYTHONDONTWRITEBYTECODE='1'
$env:OPENBLAS_NUM_THREADS='1'
$env:OMP_NUM_THREADS='1'
$env:MKL_NUM_THREADS='1'
foreach ($id in @($Current,$Evidence)) { git -C $GitRoot cat-file -e "$id^{commit}" }
if ($Previous) { git -C $GitRoot cat-file -e "$Old^{commit}" }
& $env:QR_PYTHON -B "$PSScriptRoot\verify.py"
$env:QR_ROOT=Join-Path $Target 'study'
$env:QR_RAW=Join-Path $Target 'raw'
$env:PHASE2_OUT=$env:QR_RAW
$env:PHASE2_CONTROL=$env:QR_BASE
$env:PHASE2_EXPERIMENT=$env:QR_PATCH
New-Item -ItemType Directory -Path $env:QR_ROOT,$env:QR_RAW | Out-Null
foreach ($f in @('scripts','plans','sequences','subsets','coarse-probes.json','boundary-probes.json','snapshots.json','requirements.txt','patch.json','support-9031e3af.patch')) {
    Copy-Item -LiteralPath (Join-Path $Distribution $f) -Destination $env:QR_ROOT -Recurse
}
foreach ($k in $Paths.Keys) {
    $Tree = [Environment]::GetEnvironmentVariable($k,'Process')
    $Commit = if ($k -eq 'FIT_EVIDENCE') { $Evidence } elseif ($k -like 'QR_ORIG*') { $Old } else { $Current }
    git -C $GitRoot -c core.autocrlf=true worktree add --detach $Tree $Commit
    if ((git -C $Tree rev-parse HEAD) -ne $Commit -or (git -C $Tree status --porcelain)) { throw "Bad initial checkout $k" }
    Write-Output "$k = $Tree"
}
Write-Output 'Clean detached checkouts ready. Run the archival replay if desired, then the untouched baseline before applying the patch.'
