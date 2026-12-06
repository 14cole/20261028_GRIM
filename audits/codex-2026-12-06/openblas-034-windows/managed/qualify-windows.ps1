# Run on Windows x64 after Linux qualification. The first argument is the GHOST checkout.
param([Parameter(Mandatory=$true)][string]$Product, [ValidateSet("funded","channel","suite","specified")][string]$Case, [string]$StockPython)
$ErrorActionPreference = 'Stop'
$Exp = Split-Path -Parent $PSScriptRoot
$results = Join-Path $Product 'results-managed-win'
New-Item -ItemType Directory -Force -Path $results | Out-Null
Get-CimInstance Win32_Processor | Select-Object Name,NumberOfCores,NumberOfLogicalProcessors | ConvertTo-Json | Set-Content "$results/machine.json"
$managed = Join-Path $env:RUNNER_TEMP 'g34'
New-Item -ItemType Directory -Force -Path $managed | Out-Null
Copy-Item "$PSScriptRoot/pixi.toml","$PSScriptRoot/pixi.lock" $managed
pixi install --locked --manifest-path "$managed/pixi.toml"
if ($LASTEXITCODE) { exit $LASTEXITCODE }
# pefile is needed solely for the research process's import-address measurement.
$probe = Join-Path $env:RUNNER_TEMP 'pe34'
python -m pip install --target $probe --no-deps pefile==2024.8.26
if ($LASTEXITCODE) { exit $LASTEXITCODE }
$env:PYTHONPATH = "$probe;$Product;$Product/tools/GHOST"
$env:GHOST_QUAL_PROVIDER = 'managed'
$env:OPENBLAS_NUM_THREADS = '2'
$env:OMP_NUM_THREADS = '2'
$env:QT_QPA_PLATFORM = 'offscreen'
$env:PYTHONDONTWRITEBYTECODE = '1'
Push-Location $Product
try {
    $call = @('run','--locked','--manifest-path',"$managed/pixi.toml",'python')
    if ($Case -eq 'specified') {
        $env:OPENBLAS_CORETYPE = 'Haswell'
        & pixi @call "$Exp/measure_win.py" "$results/specified" "$Exp/specified.py" --budget 13 --out $results
        exit $LASTEXITCODE
    }
    if ($Case -eq 'channel') {
        $env:OPENBLAS_CORETYPE = 'Haswell'
        & pixi @call "$Exp/measure_win.py" "$results/channel" "$Exp/channel.py" $results
        exit $LASTEXITCODE
    }
    & pixi @call -c 'import numpy,scipy,matplotlib,PySide6,psutil,PIL,imageio_ffmpeg,mpmath,pythoncom; import GRIM_Backend.ui.app'
    if ($LASTEXITCODE) { exit $LASTEXITCODE }
    if ($Case -eq 'funded') {
        if (-not $StockPython) { $StockPython = Join-Path $Product '.venv/Scripts/python.exe' }
        if (-not (Test-Path $StockPython)) { throw "The healthy stock-field control requires the pinned product Python executable." }
        Remove-Item Env:GHOST_QUAL_PROVIDER
        & $StockPython "$Exp/measure_win.py" "$results/stock" "$Exp/funded.py" stock $results
        if ($LASTEXITCODE) { exit $LASTEXITCODE }
        $env:GHOST_QUAL_PROVIDER = 'managed'
        & pixi @call "$Exp/measure_win.py" "$results/candidate" "$Exp/funded.py" candidate $results
        if ($LASTEXITCODE) { exit $LASTEXITCODE }
        & pixi @call "$Exp/compare_fields.py" $results
        exit $LASTEXITCODE
    }
    $env:OPENBLAS_NUM_THREADS = '1'
    $env:OMP_NUM_THREADS = '1'
    Push-Location "$Product/tools/GHOST"
    try { & pixi @call -m unittest discover -s "$Product/tools/GHOST/tests" -v *> "$results/suite.txt"; $status = $LASTEXITCODE }
    finally { Pop-Location }
    Get-Content "$results/suite.txt" -Tail 14
    exit $status
}
finally { Pop-Location }
