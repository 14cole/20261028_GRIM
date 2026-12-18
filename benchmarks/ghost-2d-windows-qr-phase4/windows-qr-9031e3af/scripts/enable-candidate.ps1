# Apply only the kit patch in an already prepared disposable detached tree.
$ErrorActionPreference='Stop'
$PSNativeCommandUseErrorActionPreference=$true
$Root = Split-Path -Parent $PSScriptRoot
$Spec = Get-Content -LiteralPath "$Root\patch.json" -Raw | ConvertFrom-Json
$File = Join-Path $Root $Spec.file
if ((Get-FileHash -LiteralPath $File -Algorithm SHA256).Hash -ne $Spec.patch_sha256) { throw 'Patch hash mismatch' }
if ($env:QR_BASE -eq $env:QR_PATCH) {throw 'Use separate checkouts'}
foreach ($t in @($env:QR_BASE,$env:QR_PATCH)) {
    if ((git -C $t rev-parse HEAD) -ne $Spec.base -or (git -C $t rev-parse --abbrev-ref HEAD) -ne 'HEAD' -or (git -C $t status --porcelain)) {
        throw 'Require clean, detached checkouts at the declared baseline.'
    }
}
if (Test-Path -LiteralPath "$env:QR_PATCH\tools\GHOST\tests\test_twod_support_qr.py") {throw 'An ignored QR test is already present.'}
git -C $env:QR_PATCH -c core.whitespace=cr-at-eol apply --check $File
git -C $env:QR_PATCH -c core.whitespace=cr-at-eol apply $File
git -C $env:QR_PATCH -c core.whitespace=cr-at-eol diff --check
git -C $env:QR_PATCH -c core.whitespace=cr-at-eol apply --reverse --check $File
Push-Location -LiteralPath $PSScriptRoot
try {
    & $env:QR_PYTHON -B -c "from post import provenance; provenance()"
} finally { Pop-Location }
