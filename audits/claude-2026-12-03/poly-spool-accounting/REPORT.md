# Polynomial spool accounting correction: independent review

**Verdict: merge `resident-accounting.patch`.** It is a real accounting error, the one-line fix makes the ledger equal the
bytes actually held at every stage I measured, and nothing else changes. I found **no complete solve that main loses because
of it**: on my material body the admission decision, the fields and the certification were the same on main and on the patch
at every budget. The false refusal exists only in the controlled storage test.

**Separate defect found, not caused or fixed by this patch:** with `GHOST_POLYNOMIAL_PAIR=auto`, main crashes on my two-material
body at 6 GHz (`AttributeError: 'HMatrixOperator' object has no attribute 'projection_plan'`). The default path solves the same
case. Details in section 4. This one is a demonstrated lost solve on the opt-in path.

Reviewed: main `5d39208`, patch from `codex/ghost-paired-spool-reload-validation-2026-12-03` at `53c9581`
(`audits/codex-2026-12-03/paired-spool-reload/poly/resident-accounting.patch`). My plan and expected byte counts were committed
(`74ea37e`, `PLAN.md`) before I opened Codex's README, results or the patch; the patch was applied to a scratch copy unread.
Host: one Linux container (glibc), 4 logical CPUs, about 15 GiB RAM. No Windows, macOS or 32 GB machine was tested.

## 1. Controlled fixture: bytes at each stage

`probe.py` builds an operator with GHOST's own classes from hand-made dense tiles: 4,096 unknowns, 1,024 tiles of 262,144 bytes,
payload P = 268,435,456 bytes, metadata M = 525,312 bytes. "Live" is the summed size of the tile arrays actually held.

| Stage | Live tile bytes | Charged, main | Charged, patch | Predicted for a correct fix |
|---|---:|---:|---:|---:|
| Built, first spool on disk, never loaded | 0 | 525,312 | 525,312 | M |
| A. Loaded, before the second save | 268,435,456 | 268,960,768 | 268,960,768 | M + P |
| B. Tiles on disk | 0 | **268,960,768** | 525,312 | M |
| C. Reload, 256 tiles back | 67,108,864 | **268,960,768** | 67,634,176 | M + 256 tiles |
| C. Reload, 512 tiles back | 134,217,728 | **268,960,768** | 134,743,040 | M + 512 tiles |
| C. Reload, 768 tiles back | 201,326,592 | **268,960,768** | 201,851,904 | M + 768 tiles |
| D. Restored | 268,435,456 | 268,960,768 | 268,960,768 | M + P |

Every prediction in `PLAN.md` held exactly. With the patch, charged = M + live at every reading, so a live array is never
uncharged. Main overcharges by exactly the bytes that are on disk. The plain `StreamedOperator` (the TE side) already reads
M + live on main and is unchanged by the patch. The restored operator's product with a test vector is identical to the one
before the save on both trees.

## 2. Does an underfunded reload still refuse?

Same fixture, RAM grant lowered just before the reload. The reload needs P + 16 MiB = 272 MiB of new memory.

| Grant | Freed heap returned first | Main | Patch |
|---:|---|---|---|
| 1,024 MiB | no | loaded | loaded |
| 600 MiB | no / yes | loaded | loaded |
| 400 MiB | yes | **refused** (ledger says 256.5 MiB owned) | loaded |
| 400 MiB | no | refused | refused (process RSS still 260 MiB above baseline) |
| 200 MiB | no / yes | refused | **refused** (272 MiB needed, 196 MiB admitted) |

- The truly underfunded case still refuses with the patch. The 16 MiB workspace, the per-tile check and the checksums are untouched.
- The patch changes the outcome only when the process has actually given the freed pages back. On this host that was not
  reliable: in one run RSS fell on its own after the save, in the others it stayed 260 MiB high until `malloc_trim`. When it
  stays high, the RSS term in `require_reload` charges about the same amount as the phantom did, and main and patch both refuse.
  `RetainedOperatorSpool.restore()` does not release freed heap before its admission (the ordinary TM reload has done so since
  PR 30). The same holds for the plain TE operator: at 400 MiB it refused on both trees and loaded on both after a release.
  This differs from Codex's host, where RSS fell without help. It is not a reason to hold this patch.
- Codex's own tests reproduce here on main `5d39208`: `test_resident.py` 17 of 18 mismatches on main, 0 with the patch;
  `restored_partner.py 600` refused on main, restored with the patch.

## 3. One material geometry through the opt-in path

Fixture (`nested.py`, `results/nested_auto.geo`): lossy dielectric pentagon (eps 3 - 0.15i) in air with a nested core
(eps 5 - 0.3i, mu 1.4 - 0.1i), automatic panel density. Certified adaptive solve, explicit Compressed, 3 GHz, 180 angles, both
polarizations. Quadratic 480 unknowns, cubic 720. Reference: Dense certified at 9 GiB. `results/score.txt` has every run.

| Run | Main | Patch |
|---|---|---|
| Default (variable unset), 9 GiB | published, certified, 2.7e-13 vs Dense | bit-identical to main |
| `auto`, 9 / 4.5 / 2.25 / 1.125 GiB | projected + both cubic operators reused; 2.7e-13 vs Dense | same actions; bit-identical to main |
| Phantom charge on the TM operator while on disk | 8,294,400 bytes | 0 |
| `auto`, lowest grant still paired (searched to 4.5 MiB) | 0.9141 GiB | 0.9141 GiB |
| `auto` just below (0.9097 GiB) | independent assembly, "joint polynomial storage exceeds reservation", published | same |
| `auto` or default, 0.5625 and 0.28125 GiB | published (non-adaptive mesh; 1.6e-3 from the 9 GiB reference) | bit-identical to main |
| 0.140625 GiB | refused at entry (0.21 GiB needed) | same |
| Reload refusals during any run | 0 | 0 |

- **Admission decision:** unchanged by the patch at every grant. The decision is made by the up-front joint plan, which includes
  a 224 MiB projection workspace; an 8 MiB overcharge at restore time never comes near it.
- **Both polarizations vs funded reference:** 2.7e-13 worst case wherever the paired path ran; fields bit-identical between trees.
- **Default independent assembly:** bit-identical between trees at 9, 0.5625 and 0.28125 GiB.
- Larger case to enlarge the overcharge: 6 GHz with `GHOST_HMATRIX_MIN_UNKNOWNS=100000` (non-default; cubic 1,416 unknowns,
  phantom 32,080,896 bytes on main, 0 with the patch). Same result: both trees pair down to 1.0042 GiB, fall back at 0.9965 GiB,
  no restore refusal, fields bit-identical at 9 GiB. A 12 GHz attempt failed the condition-number gate for unrelated reasons.

**Accounting error versus lost solve.** The accounting error is demonstrated on a real certified solve (ledger charges
8.3 MB / 32 MB that is on disk). A lost or changed complete solve from it is not demonstrated: I looked across 9 grants per
tree at two sizes and found none. If a restore were refused, the `MemoryError` would not be caught in `_projected_regional`
(it handles `OSError` only), so it could cost the solve; I could not make that happen in a real run.

## 4. Separate defect: opt-in path crashes when the cubic system is hierarchical

`results/crash6_main_auto.json`: same body at 6 GHz, default settings plus `GHOST_POLYNOMIAL_PAIR=auto`, 9 GiB. Raised
`AttributeError: 'HMatrixOperator' object has no attribute 'projection_plan'` 3 s in. Same on the patched tree. With the
variable unset the solve publishes and certifies (`crash6_main_off.json`).

Cause as I read it: `_projected_regional` guards with `hierarchical_selected(len(fine_mesh.nodes))` (708 nodes, below 1,024),
but the operator is chosen by system unknowns (1,416 for this two-region body, above 1,024). The fine operator comes back
hierarchical and `project_operator` cannot use it. The exception is not a `MemoryError` or `OSError`, so nothing falls back.
Any multi-region body whose cubic mesh has between about 512 and 1,023 nodes should hit it. Suggested fix for Codex: compare
the system unknown count (the oracle's `n`) instead of the node count, or check the returned operator's type before projecting.

## 5. Tests

Each file in `tools/GHOST/tests` run separately on both trees (`results/tests_by_file.txt`): 18 files, 81 tests pass on main and
81 on the patch, same counts per file. Not run: `test_solver_tab_sweep.py` (GUI). `test_geometry_validation_report.py` hangs
after its fourth test in this headless container on both trees (stopped at 240 s), so it says nothing about the patch.

## Reproduce

```sh
cd audits/claude-2026-12-03/poly-spool-accounting
S=$(mktemp -d); mkdir $S/m5d $S/m5d_fix
git archive 5d39208 tools/GHOST | tar -x -C $S/m5d; git archive 5d39208 tools/GHOST | tar -x -C $S/m5d_fix
git show 53c9581:audits/codex-2026-12-03/paired-spool-reload/poly/resident-accounting.patch | git -C $S/m5d_fix apply -p1
for t in m5d m5d_fix; do
  for k in spooled streamed; do python probe.py --root $S/$t --kind $k --out results/stages_${t}_$k.json; done
  for g in 600 400 200; do python probe.py --root $S/$t --kind spooled --grant-mib $g --trim --out results/grant${g}_${t}_spooled_trim.json; done
  python probe.py --root $S/$t --kind spooled --grant-mib 400 --out results/grant400_${t}_spooled.json
done
python nested.py 0 0 results/nested_auto.geo
S=$S bash run_material.sh && python score.py > results/score.txt
python find_threshold.py --root $S/m5d --tag main --freq 3 --lo 0.5625 --hi 1.125      # and --root $S/m5d_fix --tag patch
python find_threshold.py --root $S/m5d --tag main --freq 6 --hmin 100000 --lo 0.28125 --hi 2.25 --steps 8
python polyrun.py --root $S/m5d --geo results/nested_auto.geo --freq 6 --budget 9 --pair auto --out results/crash6_main_auto   # the crash
```

## Limits

- One host, one allocator. Whether freed pages return to the OS without `malloc_trim` varied between runs here.
- One material geometry at two sizes. Paired-path bodies are small by construction (cubic system below the hierarchical
  threshold), so the overcharge in real runs was at most 32 MB.
- Wall times were taken with other jobs running at times and are not a speed comparison.
