# Reproducing the Windows comparison

[Report](README.md) · [Data guide](NOTES.md) · [Verify the recorded tables without running GHOST](VERIFY.md)

This record describes a completed, bounded experiment. A fresh run requires its own scheduling approval. The current assignment excludes the large fan, a large dense solve, concurrent measurements and any change to machine settings. Use a trusted existing Windows environment. Keep user work and all prior evidence separate.

## Inputs

| Case | Description | GHz | Panels | Nodes | Unknowns |
| --- | --- | ---: | ---: | ---: | ---: |
| ramp | One bent sheet, linearly varying complex impedance | 4.2 | 1421 | 1422 | 1422 |
| strips | Two separated bent and straight sheets with distinct constant impedances | 2.7 | 1329 | 1331 | 1331 |
| fansmall | Three disjoint sheets, mixed constant and varying impedances | 2.75 | 1740 | 1743 | 1743 |
| loose | Lossy dielectric body and a separate sheet | 1.2 | 1388 | 1389 | 2055 |
| cards | Warped, scaled pair of strips with distinct impedances | 16.0 | 15218 | 15220 | 15220 |

Use the unmodified [kit instructions](https://github.com/14cole/20261028_GRIM/blob/9f84c262075accdf78937785053ebffbbb1bf9a8/README.md), [fixed geometries](https://github.com/14cole/20261028_GRIM/blob/9f84c262075accdf78937785053ebffbbb1bf9a8/shapes.py), [scene transforms](https://github.com/14cole/20261028_GRIM/blob/9f84c262075accdf78937785053ebffbbb1bf9a8/scenes.py), [shared queries](https://github.com/14cole/20261028_GRIM/blob/9f84c262075accdf78937785053ebffbbb1bf9a8/candidates.py), [workspace changes](https://github.com/14cole/20261028_GRIM/blob/9f84c262075accdf78937785053ebffbbb1bf9a8/memory.py), [driver](https://github.com/14cole/20261028_GRIM/blob/9f84c262075accdf78937785053ebffbbb1bf9a8/measure.py) and [same-mesh capture](https://github.com/14cole/20261028_GRIM/blob/9f84c262075accdf78937785053ebffbbb1bf9a8/sweep_case.py). All scenes use metres and a global graded P1 mesh. Use 0° through 360° inclusive in 1° steps for both VV and HH. Each channel receives 256 then 105 original columns. Do not remove the closing angle. The [channel order](https://github.com/14cole/20261028_GRIM/blob/9031e3af37857db4cd78c330b57722d0f03885a4/tools/GHOST/ghost_backend/twod/solver.py#L3023) is VV/TE followed by HH/TM.

The small shapes come from the kit's fixed orientation and material templates. Ramp and strips use the 2.25 panel multiplier. Fansmall uses the 280 template parameter. Loose uses the 2.25 multiplier and the dielectric with relative permittivity 3.4 − 0.08i and unit permeability. Cards uses the 26.5 multiplier and the kit's nonlinear coordinate warp. The kit generates its own validation draws beginning at 4100500 for these cases. Consult each row's seed and scene digest in [runs.csv](data/runs.csv).

## Prepare byte-exact exports

Use two read-only Git object stores containing main `9031e3af37857db4cd78c330b57722d0f03885a4` and the standalone kit `9f84c262075accdf78937785053ebffbbb1bf9a8`. They may be the same repository if it already contains both commits. Use the trusted Python environment, existing libraries and a new empty destination. Review source before executing any code. Keep Git checkout conversion off. Six pinned Python files already contain CRLF in Git. Normalizing those bytes changes the official digests. The example below reads the original blobs and rejects drift, path escapes and reuse.

From the root of this evidence package, set `$MainRepo`, `$KitRepo` and `$Work` to absolute paths, and `$Py` to the existing CPython executable. The destination `$Work` must not exist. Run in PowerShell 7 with UTF-8 input.

~~~powershell
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true
$Evidence = (Get-Location).Path
@'
import hashlib, json, subprocess, sys
from pathlib import Path
if not __debug__:
    raise RuntimeError("Assertions required")
main, kit, work = map(Path, sys.argv[1:])
manifest = json.loads(Path("data/environment.json").read_bytes())
def git(repo, *args, data=None):
    return subprocess.check_output(["git", "--no-lazy-fetch", "--no-replace-objects",
        "-c", "core.autocrlf=false", "-C", str(repo), *args], input=data)
def sha(b):
    return hashlib.sha256(b).hexdigest()
def export(repo, treeish, expected_tree, dest, count, expected):
    tree = git(repo, "rev-parse", treeish).decode().strip()
    assert tree == expected_tree
    entries = []
    for line in git(repo, "ls-tree", "-rz", tree).split(b"\0"):
        if not line:
            continue
        meta, path = line.decode("utf-8").split("\t", 1)
        mode, kind, oid = meta.split()
        assert mode in ("100644", "100755") and kind == "blob"
        assert not set(path.split("/")) & {"", ".", ".."} and ":" not in path and "\\" not in path
        entries.append((path, oid))
    assert len({p.casefold() for p, oid in entries}) == len(entries) == count
    raw = git(repo, "cat-file", "--batch", data="".join(h+"\n" for p,h in entries).encode())
    i, index = 0, {}
    for name, oid in entries:
        j = raw.index(b"\n", i)
        actual, kind, size = raw[i:j].split()
        assert actual.decode() == oid and kind == b"blob"
        blob = raw[j+1:j+1+int(size)]
        i = j + int(size) + 2
        assert hashlib.sha1(b"blob " + size + b"\0" + blob).hexdigest() == oid
        f = dest / name
        assert f.resolve().is_relative_to(dest.resolve())
        f.parent.mkdir(parents=True, exist_ok=True)
        with f.open("xb") as handle:
            handle.write(blob)
        index[name] = sha(f.read_bytes())
    assert i == len(raw)
    assert sha(json.dumps(index, sort_keys=True, separators=(",", ":")).encode("ascii")) == expected
    return index
work.mkdir()
g, k = work/"export/tools/GHOST", work/"kit"
a = export(main, manifest["main"]+":tools/GHOST", manifest["main_ghost_tree"],
           g, manifest["source_count"], manifest["source_file_map_sha256"])
b = export(kit, manifest["kit"]+"^{tree}", manifest["kit_tree"],
           k, manifest["kit_count"], manifest["kit_file_map_sha256"])
assert b == manifest["verified_kit"]
assert all(b[n] == h for h,n in (line.split("  ",1) for line in (k/"SHA256SUMS").read_text().splitlines()))
assert all(a["ghost_backend/"+n] == h for n,h in json.loads((k/"pins.json").read_bytes()).items())
for obj in json.loads((g/"NATIVE_LIBRARIES.json").read_bytes())["libraries"]:
    assert a[obj["path"]] == obj["sha256"]
    assert a[obj["source"]] == obj["source_sha256"]
    assert (g/obj["path"]).stat().st_size == obj["bytes"]
print("Verified",len(a),"GHOST files and",len(b),"kit files")
'@ | & $Py -I -B - $MainRepo $KitRepo $Work
$G = Join-Path $Work 'export/tools/GHOST'
$Kit = Join-Path $Work 'kit'
$Out = Join-Path $Work 'capture'
~~~

## Frozen invocation order

The following commands express the kit invocations for a separately authorized run. Use them only under the reviewed process guard described below. Start from the new kit directory. Use a fresh private temporary subdirectory per invocation. The parent environment must contain no GHOST overrides. In the child the kit sets the export path, disables mirror LU and selects standard fitting. The dense arm requests 5 GiB, direct RHS and in-memory dense residuals. Other arms request 2 GiB, compressed factorization and automatic angular reconstruction. The planner has final admission authority.

~~~powershell
Set-Location -LiteralPath $Kit
if (Test-Path -LiteralPath $Out) { throw 'Preserve existing captures' }
if (Get-ChildItem Env: | Where-Object Name -Like 'GHOST_*') { throw 'Unexpected override' }
foreach ($t in 1,4) {
    foreach ($case in 'ramp','strips','fansmall','loose') {
        foreach ($arm in 'stock','paired','light','dense') {
            & $Py -I -B measure.py $G $Out $case $arm --threads $t
            if ($LASTEXITCODE -ne 0) { throw 'Keep failed measurement and stop' }
        }
    }
    & $Py -I -B check.py $Out --threads $t
    if ($LASTEXITCODE -ne 0) { throw 'Stop at audit failure' }
    if ($t -eq 1) {
        & $Py -I -B test_check.py $Out
        if ($LASTEXITCODE -ne 0) { throw 'Stop at checker failure' }
    }
}
~~~

Confirm native library identity, all four small scenes and both budgets passed before permitting the next group. Check 361 inputs per channel in the angular sweep record and the four delivered batch widths. Require exact paired/light X and field bytes, equal operators, both deferred TE copies restored, no joint activation in loose, and all dense limits below. Preserve every observation and stop on failure. No repeat is authorized by these commands.

~~~powershell
foreach ($t in 1,4) {
    foreach ($j in 1,2,3) {
        $order = @('paired', 'light')
        if ($j -eq 2) { $order = @('light', 'paired') }
        foreach ($arm in $order) {
            & $Py -I -B measure.py $G $Out cards $arm --threads $t --round $j
            if ($LASTEXITCODE -ne 0) { throw 'Keep failed pair and stop' }
        }
    }
    & $Py -I -B check.py $Out --threads $t --timing cards
    if ($LASTEXITCODE -ne 0) { throw 'Comparison failed' }
}
Set-Location -LiteralPath $Evidence
~~~

## Windows observation protocol

These commands reproduce the numerical and peak-memory comparison. The Windows owner also collected supplementary process and per-column data. For matching measurement boundaries use the same supervision procedure.

1. Use the [verified host helper](https://github.com/14cole/20261028_GRIM/blob/1c1fcef1c3aaf1d9048cb02ba20561739f397999/orchestration/tools/bench/host.py) for exclusive ownership, headroom, admission and Job Object containment. Do not invoke its unrelated benchmark worker. Run a single isolated CPython child at a time. Use the same existing virtual environment through the CPython Windows direct launcher convention, suppress bytecode writes and pass the requested limit to OpenBLAS, MKL and OpenMP. No installation or service is involved.
2. Admit only with at least the arm's cap plus 1 GiB available in both physical RAM and system commit. Hold the interpreter on an stdin barrier. Confirm one active process in a kill-on-close Job Object before release. Use a 3,600 s outer limit. Stop if either reserve falls below 512 MiB, tree private usage exceeds the cap, a second solver starts, a check fails or the tree fails to exit cleanly. Each invocation has its own logs, output identity and scratch directory.
3. Invoke the reviewed kit's `measure.main()` with the exact arguments above. Use CPython local monitoring events to observe `sweep_case.entry` at return, after its timer and peak calls. Retain the existing metadata dictionary. Only for the dense reference, copy the two returned error vectors from `DenseFactor.backward_errors_by_column` when its immediate caller is the kit's `capture`. No alternate numerical operations or threshold edits are introduced. Keep all unfiltered metadata and arrays private.
4. After the kit returns, use Windows module handles and module filenames to verify that loaded GHOST libraries are the hashed files in this export. Every measurement loaded `ghost_far.dll` and `ghost_table.dll`. This checks module identity. It cannot count individual native operations. Record the reported BLAS pools and internal thread choices.
5. The [kit counters](https://github.com/14cole/20261028_GRIM/blob/9f84c262075accdf78937785053ebffbbb1bf9a8/counters.py) read peak working set and PeakPagefileUsage in MiB from GetProcessMemoryInfo. The latter is peak process commit, distinct from system commit headroom. The external observer samples current tree memory, process high-water readings and private temporary directory size at about 100 ms intervals. Use GetProcessTimes for process wall and CPU durations and verify the exit code and empty job before releasing the guard. Solver seconds enclose the execution scope. Kit elapsed also includes imports after the start of the sweep module, scene preparation and candidate installation. Process wall additionally includes interpreter startup, logging and shutdown.

## Numerical definitions

The dense run uses the same ordered mesh, excitation bytes, polarization and angle grid. For a delivered column x and RHS b, form r = b − Ax over every row using the dense matrix. The [physical metric](https://github.com/14cole/20261028_GRIM/blob/9031e3af37857db4cd78c330b57722d0f03885a4/tools/GHOST/ghost_backend/linalg/dense.py#L364-L384) is the infinity norm of r divided by the sum of the matrix infinity norm times the infinity norm of x and the infinity norm of b. The [equilibrated metric](https://github.com/14cole/20261028_GRIM/blob/9031e3af37857db4cd78c330b57722d0f03885a4/tools/GHOST/ghost_backend/linalg/workspace.py#L6-L19) uses the scaled system's induced 1-norm and the corresponding scaled vectors. Retain the original zero and nonfinite handling. Both limits are 1e-12 per column.

For each polarization, divide the absolute complex amplitude difference at every azimuth by the largest dense magnitude in that channel. Require a maximum of 1e-10. The amplitude floor of 1e-4 of that peak applies only to dB and wrapped phase diagnostics. Every angle remains in the complex comparison. The kit validates the mesh, RHS and solution hashes before reporting the dense residuals. The [checker](https://github.com/14cole/20261028_GRIM/blob/9f84c262075accdf78937785053ebffbbb1bf9a8/check.py) compares fields and statistics for the large pairs. [Six checker tests](https://github.com/14cole/20261028_GRIM/blob/9f84c262075accdf78937785053ebffbbb1bf9a8/test_check.py) include corruption controls on in-memory copies.

Hashes of field arrays use contiguous little-endian complex128 bytes in ascending azimuth order. The run hash interleaves VV and HH. Field-audit hashes use one channel. Solution and RHS hashes use the kit's C-order data bytes. Error-vector hashes use little-endian float64. Scene hashes exclude the local source path. Source maps use compact sorted JSON of POSIX-style relative paths and lowercase SHA-256 values.
