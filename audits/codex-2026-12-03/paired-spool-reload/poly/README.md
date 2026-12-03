# Disk-backed cubic operators in the opt-in polynomial pair

**The restored TM partner can be counted twice.** While its cubic coefficient tiles are on disk, the shipping ledger can still charge the full tile payload as resident, then request room to load the same payload. A shipped certified solve confirmed the accounting error. A controlled storage test reproduced a false refusal at a 600 MiB grant. A one-line correction fixed both observations.

**Release disposition.** Treat this as a separate correctness issue in the opt-in polynomial pair. Independent assembly is the default. The user's standard release candidate for the ordinary TE-to-TM spool does not need to wait for this finding. One shipped complete job still passed just above the projection admission threshold on the original implementation. We did not find a naturally failed complete job attributable to this second issue.

## Complete native solve

Production baseline `6d1b4e87609bd2c40b3fa4f56027002f77ba0b86`, Linux x86-64, glibc. The fixture was the unchanged `tools/GHOST/ghost_backend/geometry/geometries/material_examples/type4_pec_backed_coating.geo`, a lossy dielectric square coating over a PEC core. At 8 GHz, the certified solver ran Compressed with adaptive meshing, both polarizations, 180 monostatic angles, and one CPU. Observation hooks recorded the real spool and ledger without changing any result or allocating test ballast. Grants below are genuine `memory_allocation_scope` settings.

| Assembly | Grant | Result |
|---|---:|---|
| Default independent assembly | ordinary | Certified; zero retained cubic spools |
| Opt-in joint pair, original code | ordinary | Certified; two retained cubic spools restored |
| Opt-in joint pair, original code | 0.65 GiB | Certified; two retained cubic spools restored |
| Opt-in joint pair, accounting patch | 0.65 GiB | Certified; two retained cubic spools restored |
| Opt-in joint pair, original code | 0.64 GiB | Joint plan declined at 0.64664 GiB required; independent assembly certified |

All 360 published complex amplitudes were byte-identical in the five jobs. The reported residual maximum was 3.66e-13 throughout. The final job output reported 161 panels and 714 maximum system DOFs. The earlier shared step had 352 coarse and 528 fine DOFs. Each fine file contained 4,460,544 bytes.

At TM's actual restore, shipping `SpooledOperator` had zero tiles and was registered in the active ledger. Its `resident_bytes` property and the ledger both reported 4,528,192 bytes before reading, and exactly the same amount after all tiles were resident. The actual per-operator metadata accounted for 67,648 bytes. The missing decrease was precisely the 4,460,544 bytes on disk. In the control, the baseline and final numbers were 67,648 and 4,528,192 bytes. The TE file already followed that behavior on the original tree.

## Which inputs reach the path

`GHOST_POLYNOMIAL_PAIR=auto` enables it. On a single-frequency eligible adaptive P2/P3 job, `compressed.runtime._projected_regional` checks compatible regional TE/TM layouts, the shared coarse/fine storage and inverse requirement, and combined phase headroom. It bypasses projection when the fine mesh selects hierarchical assembly. On the fixture the initial joint requirement was 0.6466395855 GiB. These checks strongly limit the real-world consequence of the overcount.

The joint build stores fine TE using `RetainedOperatorSpool`. It loads the first TM polarization file to project that operator and then stores the fully loaded TM operator in a second `RetainedOperatorSpool`. That second store clears the tiles and sets `spooled_payload_bytes`. The generic `StreamedOperator.resident_bytes` accounts for that value. The loaded `SpooledOperator.resident_bytes` override returned `self.bytes` unconditionally. The resulting overcount reaches `execution.memory_budget.MemoryBudget.owned` and `require_reload`. A `RetainedOperatorSpool.restore` MemoryError propagates past the local `_projected_regional` OSError recovery. Higher-level adaptive/backend recovery may still proceed.

The proposed `resident-accounting.patch` delegates the already-loaded object's resident calculation to its parent. The existing initial spool accounting still prices its partial initial load. Further saves and restores then follow their actual `spooled_payload_bytes`. The hard cap, additional 16 MiB workspace, per-tile admission, checksums and incremental loading are unchanged by the patch.

## Controlled storage checks

These use deterministic high-rank synthetic coefficients and GHOST's production tile construction, file I/O, checksum and admission code. Each large operator has 4,096 unknowns, 4,096 full 64×64 tiles and a 256 MiB file; the ledger is given 128 MiB of process overhead. These cases isolate the storage checks, omit projection, inverse and fields, and do not establish that a field job of this size would pass ordinary joint planning.

- **Ordinary fine TE storage.** After spooling a plain `StreamedOperator`, stock RSS fell to 68.76 MiB from an entry baseline of 67.02 MiB. A 412 MiB cap restored all 256 MiB, with and without an extra attempt to release heap pages. A 460 MiB control also restored. With the one-line patch and an extra heap release, a 384 MiB cap still refused. A 256 MiB payload plus 16 MiB workspace and at least 128 MiB overhead genuinely exceeds this cap. This experiment gives no reason to add a blanket trim to the polynomial method.
- **Fine TM retained for the second time.** Build the real paired operators, spool the fine TE, load TM, spool TM, release TE and its file, and ask to restore TM. Both test processes called garbage collection and the same heap-release helper ahead of the admission. Under the same 600 MiB cap, the original ledger charged 268,961,792 bytes for the 526,336 bytes of metadata and refused a 272 MiB incremental allocation (215.50 MiB available). The corrected ledger reported 526,336 bytes and restored every tile; its final tracked payload was 268,961,792 bytes. Reclaiming free pages alone did not remove the double charge.
- **Fast regression.** The 64-DOF, 16-tile case checks the resident property and actual active-ledger ownership against the sum of physically held tile arrays and metadata at each restore event. Seventeen of 18 observations failed before correction; all 18 passed after correction (17 distinct payload sizes). A per-tile reload still checks every stored hash.

## Reproduce

Set `study` to this directory. Run from the repository root with the standard dependencies and native GHOST libraries. The baseline command for `test_resident.py` is expected to exit with an assertion. The other commands below complete successfully, including the tests that record a deliberate refusal as JSON.

```sh
study=/absolute/path/to/poly
base=$(mktemp -d)
trial=$(mktemp -d)
out=$(mktemp -d)
commit=6d1b4e87609bd2c40b3fa4f56027002f77ba0b86
git archive "$commit" tools/GHOST | tar -x -C "$base"
git archive "$commit" tools/GHOST | tar -x -C "$trial"
git -C "$trial" -c core.whitespace=cr-at-eol apply "$study/resident-accounting.patch"
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
export PYTHONPATH="$base/tools/GHOST"
GHOST_POLYNOMIAL_PAIR=off python "$study/geometry.py" "$out/geometry-off.json" --fields "$out/off.npy"
GHOST_POLYNOMIAL_PAIR=auto python "$study/geometry.py" "$out/geometry-auto.json" --fields "$out/on.npy"
GHOST_POLYNOMIAL_PAIR=auto python "$study/geometry.py" "$out/geometry-065-stock.json" --grant .65 --fields "$out/stock.npy"
GHOST_POLYNOMIAL_PAIR=auto python "$study/geometry.py" "$out/geometry-064-stock.json" --grant .64 --fields "$out/064.npy"
python "$study/pressure.py" 412 "$out/pressure-412-stock.json"
python "$study/pressure.py" 412 "$out/pressure-412-release.json" --external-release
python "$study/pressure.py" 460 "$out/pressure-460-stock.json"
python "$study/restored_partner.py" 600 "$out/double-600-stock.json"
python "$study/test_resident.py" "$out/regression-stock.json"
export PYTHONPATH="$trial/tools/GHOST"
python "$study/test_resident.py" "$out/regression-proposed.json"
python "$study/restored_partner.py" 600 "$out/double-600-proposed.json"
python "$study/pressure.py" 384 "$out/pressure-384-proposed-release.json" --external-release
GHOST_POLYNOMIAL_PAIR=auto python "$study/geometry.py" "$out/geometry-065-proposed.json" --grant .65 --fields "$out/proposed.npy"
python "$study/compare_fields.py" "$out/off.npy" "$out/on.npy" "$out/stock.npy" "$out/proposed.npy" "$out/064.npy"
```

Recorded commands also pinned CPU affinity to one available core (CPU 4) via `taskset`. Elapsed times are descriptive and are not a throughput comparison. Allocator behavior is host-specific. The accounting calculation derives from live array sizes. There was no Windows or physical 32 GB test in this investigation.
