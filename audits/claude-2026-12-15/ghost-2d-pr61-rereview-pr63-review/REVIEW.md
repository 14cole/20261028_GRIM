# GHOST 2-D: re-review of PR #61 (direct flux) and independent review of PR #63 (assembly and forward-product workspace)

Date: 2026-12-15. Reviewer's audit branch: `claude/stoic-johnson-3i6k4f`. Previous audit of PR #61/#62: commit `9ae8c42` (`audits/claude-2026-12-14/ghost-2d-pr61-pr62-review/`).

| Item | Revision |
|---|---|
| Baseline `main` | `1e208f417a5cfd4f0b3f2d295d0ca1ebbe81eee5` |
| PR #61 updated | `9ae373043f23ac216fa4fa434807746d6411225f` (previously reviewed: `5c1a5f0`) |
| PR #62 (approved earlier, used for the combination only) | `b7e6c473bc99ae7a37f44a7ace6cf7264e719cb7` |
| PR #63 | `cbc136f06309194a1c2d9ae699460232b82f7b63` |
| Windows evidence for #63 | branch `benchmarks/ghost-2d-windows-pr63` at `9146259` |
| Disposable combination | local merge of #61 + #62 + #63 onto main (never pushed) |

Host for everything I executed: Linux x86-64, 4 cores, about 15 GiB RAM, Python 3.13, NumPy 2.4.6, SciPy 1.17.1. **Nothing was executed on Windows or macOS.** Windows statements below come from reading GitHub Actions job logs and the tables on the evidence branch; they are marked "log inspection" or "table inspection".

All work was done in detached scratch worktrees. No product branch, PR or `main` was changed. Behaviour-changing experiments are in-memory patches inside my own scripts.

## Verdicts

| PR | Verdict | Blockers |
|---|---|---|
| #61 direct flux (`9ae3730`) | **Approve as an opt-in, experimental setting.** Both earlier findings (M61-1, M61-2) are resolved. Keep the flag off by default. | none |
| #63 workspace (`cbc136f`) | **Approve.** Results are bit-identical to main in every comparison I ran; it is a few percent faster in assembly. Do not describe it as a memory saving. | none |
| Combination #61 + #62 + #63 | **Compatible.** Merges cleanly, 164 tests pass with flags off and on, default results bit-identical to main. | none |

## 1. PR #61 — direct flux, updated revision

### 1.1 M61-1 (flag changed the weak partition even where direct flux was not used) — resolved

Script `scripts/m611.py`, case rotated80 at 1.46 GHz (2,896 unknowns, dense solver so that every matrix entry is visible), one process, three solves: flag off; flag on with the tile selection forced empty; flag on. Hooks record every dense matrix handed to the factorization, every assembly tile size, every graded far-quadrature call (arguments and result hashed), and the fields.

| Comparison: flag on with empty selection vs flag off | updated `9ae3730` | old `5c1a5f0` |
|---|---|---|
| Both dense matrices (TE and TM) exactly equal | **yes** (0 of 16.8 M entries differ) | no (2,571,514 entries differ, up to 1.7e-9 relative) |
| Tile sizes | equal (284 and 216 elements) | differ (216 became 199) |
| Graded quadrature calls (48) | equal | differ (48 vs 56 calls) |
| Fields (144 complex values) | bit-identical | differ, 2.6e-14 of peak |
| Same check with 4 assembly workers | matrices, tiles, quadrature (as a set) and fields equal | (tile cap of 91 hides the difference at 4 workers) |

The direct-flux plan was eligible in this case (3 of 3 plans, selection asked 48 times), so the check exercises the enabled path, not a no-op.

The same property holds in complete compressed solves: across the 63-case coverage set (section 4), "enabled with empty selection" equals "disabled" bit for bit in **63 of 63** cases.

### 1.2 M61-2 (Windows CI never enabled the flag) — resolved (log inspection)

Run 49436605471, pull-request event, head `9ae3730`, both jobs green on the merge result. Excerpts are in `ci/`.

| Question | Evidence in the job logs |
|---|---|
| Did the shipped DLL perform direct flux? | Projection-on job: driver ran `apart260 compressed --direct --check-native` and printed `native_flux_used: true`. The driver raises an error when no native evaluation returns the fourth accumulator. DLL SHA-256 `7ed3b90e…7369`. |
| Was the enabled solve compared with disabled dense LU? | Yes: `apart260 dense` (flag off, 4,160 unknowns) saved the reference; the enabled compressed solve was compared against it: VV 6.39e-12, HH 4.66e-12 of peak (limit 1e-10). My Linux numbers for the same case: 6.32e-12, 4.72e-12. |
| Is missing native support reported? | Unit test now calls `skipTest` instead of silently continuing; no skip appears in either Windows log (150 tests, 0 skipped). The driver raises `No eligible native direct-flux evaluation`. |

Remaining gap (minor): the flagged step runs only in the projection-on job, and only on apart260.

### 1.3 Attenuating-wavenumber fallback

* The new unit test (`test_attenuating_rejected_table_uses_scipy`) passes on Linux (my run) and on Windows (log inspection). It forces the kernel-table fit to be rejected and checks three entries against an independent reference at k = 1.3 − 0.9j.
* Independent check in complete solves (`scripts/fb61.py`): flag on with every table fit forced to be rejected.

| Case | Fallback calls | Wavenumbers that reached the fallback | Fields vs normal flag-on | Fields vs flag-off |
|---|---|---|---|---|
| rt_lossy | 28 | 30.6 | 8.0e-14 | 7.2e-14 |
| rt_hi | 38 | 30.6, 106.0 | 3.0e-13 | 3.6e-13 |
| d_unequal | 38 | 21.0, **38.65 − 0.45j**, 83.8 | 2.7e-13 | 3.7e-13 |

* Limit of this evidence: in none of the 39 coverage cases that used direct tiles was the fallback reached naturally (0 fallback calls). It is covered only by forced rejection. Strongly lossy regions (for example k = 107 − 88j in rt_lossy) are not eligible for direct flux at all, so the fallback only sees mildly attenuating wavenumbers.

### 1.4 Extra temporary memory on mixed tiles

The update keeps the weak tile size and lets mixed tiles hold four more complex moment arrays and a mask.

| Measurement | Flag off | Flag on, updated | Flag on, old |
|---|---|---|---|
| Traced assembly temporaries, rotated80, 1 worker | 31.7 MiB | 34.0 MiB (+2.3) | 29.0 MiB |
| Same, 4 workers | 76–84 MiB | 75–83 MiB | 75–79 MiB |
| Process peak, apart520, 4 workers | 4,545 MiB | 547–570 MiB | 545–566 MiB |
| Process peak, apart520, 1 worker | — | 440 MiB | 440 MiB |
| Process peak, probe17, 4 workers | 579 MiB | 569–601 MiB | 551–620 MiB |
| Process peak, probe17, 1 worker | — | 460 MiB | 460–461 MiB |

The extra temporaries are about 2 MiB per worker and are not visible in whole-process peaks.

### 1.5 Recheck of apart520, probe17 and asymmetric lossy gaps

PR's own driver (`scripts/benchmark_twod_direct_flux.py`, wrapped by `scripts/bx.py`), fresh process per run, updated and old revisions interleaved, 4 workers unless stated. Errors are against flag-off dense LU on the same mesh.

| Case | Setting | Seconds | Peak MiB | Max rank | Error VV / HH |
|---|---|---|---|---|---|
| apart520 | off (1 run) | 215 | 4,545 | 250 | 2.56e-12 / 2.80e-12 |
| apart520 | on, updated (3 runs) | 31.9–34.1 | 547–570 | 35 | 2.47e-12 / 3.15e-12 |
| apart520 | on, old (3 runs) | 31.9–34.2 | 545–566 | 35 | 2.46e-12 / 3.14e-12 |
| probe17 | off (1 run) | 37.1 | 579 | 36 | 8.19e-11 / 3.19e-11 |
| probe17 | on, updated (3 runs) | 36.2–40.5 | 569–601 | 36 | 3.31e-11 / 6.98e-12 |
| probe17 | on, old (3 runs) | 37.1–38.2 | 551–620 | 36 | 3.31e-11 / 6.98e-12 |
| apart260 | on, updated / old | 12.7 / 12.7–12.8 | 338 / 319–324 | 33 | 6.32e-12 / 4.72e-12 |

Native use was confirmed by the driver (`native_flux_used: true`) in every updated flag-on run. The machine was slower today than in the previous review (apart520 off 215 s vs 172–178 s); compare rows within this table only.

Lossy and near-gap cases (compressed solve vs flag-off dense LU, 144 values):

| Case | main | flag on, updated | flag on, old | updated vs old |
|---|---|---|---|---|
| rt_lossy | 9.8e-11 | 3.0e-11 | 3.0e-11 | 4e-15 |
| rt_hi | 2.5e-10 | 7.1e-11 | 7.1e-11 | 2e-13 |
| rt_100 | 7.2e-10 | **8.6e-10** | 8.6e-10 | 8e-14 |
| d_unequal | 1.6e-10 | 3.1e-11 | 3.1e-11 | 1e-14 |
| rt_mag | 2.2e-11 | 2.2e-11 | 2.2e-11 | 8e-15 |
| gaps 2e-2 … 5e-6 (5 cases) | 8.6e-12 … 1.8e-11 | 3.0e-12 … 8.4e-12 | same | ≤ 1.3e-14 |
| slabs4 (stock audit) | 1.68e-10 (audit exits 1) | 3.82e-11 (audit passes) | — | — |

### 1.6 Default path and accuracy summary (63 cases)

* Flag off equals main bit for bit: **63/63** (compressed). Flag-off dense equals the dense result of PR #63 bit for bit in 62/62 (main dense was not run separately this time; one case has no dense result, see limits).
* The flag changed fields in 38 cases. Twelve improved by more than 2×; nine got worse by more than 15 %, the largest being rt_100 (7.2e-10 → 8.6e-10, above 1e-10 on main already) and d_three (5.3e-12 → 1.2e-11). **No case moved from below 1e-10 to above it.** Cases above 1e-10 with the flag on are the same ones as on main, minus rt_hi and d_unequal.
* Updated vs old revision with the flag on: identical in 24 cases, different by at most 2.0e-13 in the others (the restored weak partition).
* Peak RAM with flag on vs main: median ratio 1.000, maximum 1.021.

### 1.7 Findings for PR #61

| Id | Severity | Finding |
|---|---|---|
| M61-1 | resolved | Verified exact equality (1.1). |
| M61-2 | resolved | Verified from Windows logs (1.2). |
| N61-3 | minor | The Windows native check runs in one of the two jobs and on one case. Acceptable for an opt-in setting. |
| N61-4 | information | The attenuating fallback is reachable only by forced rejection in my cases; natural triggers are untested. |
| N61-5 | information | rt_100 stays slightly worse with the flag (8.6e-10 vs 7.2e-10); both are above 1e-10. Existing behaviour from the previous review, unchanged by the update. |

## 2. PR #63 — assembly and forward-product workspace

The product change is 136 lines in four files: `AssemblyGeometry` keeps the stored endpoints and panel ids and uses a fixed-width node-to-element table on ordinary meshes; `_assemble_multi` reuses them; `HMatrixOperator.matmul` composes the permutation with each block row's column gather instead of copying the permuted input.

Unit suites I ran on Linux: #63 146 tests OK with projection off and on (0 skipped); #61 150 tests OK with the flag off and on (0 skipped). Windows CI for #63 (run 49424613758, log inspection): 146 tests OK in both jobs, the four new workspace tests listed as ok, foil2 audit 8.6e-13 / 5.5e-13.

### 2.1 Unit-level checks (`scripts/u63.py`, run on main and on #63)

| Area | What was checked | Result |
|---|---|---|
| Node-to-element lookup | 3,000 random meshes (open/closed chains, junctions of 1–8 elements, isolated nodes at start/middle/end, random and permuted numbering, 2–4 nodes per element), 36,000 queries with int64/int32/list/reversed/unique id sets, against brute force | 0 wrong. On #63, 1,218 meshes used the new fixed-width table and 1,782 the variable-length path |
| Endpoint and panel ownership | `p1` equals each element's stored endpoint (also where `p0 + segment` does not reproduce it: 3,000/3,000 meshes), `panel_index` int64 and equal, both read-only, no memory shared with the elements, normals and `p0` equal | all pass |
| Products | 3 operators (377, 1,500, 2,603 unknowns, non-symmetric complex kernel, non-identity permutation), 15 input kinds (contiguous, single column, vector, strided columns, strided both ways, reversed views, Fortran order, real, complex64, float32, integer, 300 columns, read-only, nested lists, unit columns) × plain/transpose/adjoint × 1 and 4 workers | every product equals the position-order product main uses; 1 and 4 workers equal; inputs unmodified; no aliasing; **135/135 digests identical between main and #63** |
| Identities | ⟨v, A u⟩ = ⟨Aᵀ v, u⟩ and adjoint version; unit columns reproduce matrix columns | 1e-15 and 3e-12 (compression tolerance) |
| Invalid input | short, empty, NaN, 3-D, bad mode | all rejected |

`normals_arr` in the unprepared path is the same stack of element normals the old code rebuilt; in the prepared path it is `prepared_geometry.normals`, built from the same elements.

One behaviour difference found (N63-1, nit): a negative node id made the old lookup raise by accident; on the fixed-width path it now wraps to the last node silently. No caller passes negative ids.

### 2.2 Stock 1–10 GHz airfoil comparison (reproduced)

`scripts/sweep63.py` runs the unchanged stock runner (`run_local_monostatic_exploratory.py`: compressed, P1, 20 panels per wavelength, 361 angles, batch 256, 4 threads; 2,940 to 28,402 unknowns). Fresh process per run, order **B1, A1, A2, B2** (Windows used A1, B1, B2, A2). A = main, B = #63. Nothing else ran on the machine.

| Run | Wall s | Assembly s | Factorization s | Solve s | Peak RSS MiB |
|---|---|---|---|---|---|
| B1 | 985.1 | 711.1 | 104.9 | 60.7 | 3,035.9 |
| A1 | 1,005.7 | 737.4 | 102.3 | 59.5 | 3,219.4 |
| A2 | 1,024.9 | 748.9 | 104.6 | 61.1 | 3,357.2 |
| B2 | 969.2 | 698.3 | 103.9 | 60.5 | 3,394.1 |
| B vs A (means) | **−3.8 %** | **−5.2 %** | +0.9 % | +0.5 % | −2.2 % (not significant) |

* Raw complex fields: all 7,220 values per run (10 frequencies × 361 angles × VV, HH) are **bit-identical across the four runs**.
* B was faster in both pairs (−2.0 % and −5.4 %). Run-to-run spread: A 1.9 %, B 1.6 %.
* Peak RSS: B runs 3,036 and 3,394 MiB, A runs 3,219 and 3,357 MiB. The two B runs differ from each other by more than B differs from A. There is no reliable memory change in either direction.
* No interval without solver CPU use in any run (0.25 s sampling; longest low-CPU stretch 0.0 s).

Windows evidence, recomputed from its tables only (`scripts/winev.py`; I did not run the evidence scripts): −3.07 % wall, −4.21 % assembly, peak +0.08 %, B faster at 9 of 10 frequencies, fields reported bit-identical. These agree with the report on that branch and with my Linux result.

### 2.3 Attribution of the 8 GHz pause and the HH retries

| Observation | Evidence | Attribution |
|---|---|---|
| Windows run B2 took 70.1 s at 8 GHz vs 59.0 s in B1 | Table inspection: sampled CPU seconds are the same in both runs (103.16 vs 103.19 s); a 9.85 s interval had no solver CPU while the system was busy for 6.7 s; B1, with the same code, shows no pause; excluding 8 GHz the B advantage is −4.6 % | **Not caused by the code path of #63** as far as this evidence goes: same work, extra idle time, one occurrence. The changed code has no locks, I/O or waiting. I could not reproduce any pause on Linux (four runs). A Windows-side cause cannot be confirmed from here |
| Windows HH first-batch retries at 8, 9, 10 GHz | Table inspection: rejected errors 1.192e-12, 1.873e-12, 1.913e-12, identical to all digits on A1, A2, B1, B2 | **Existing behaviour of main**, unchanged by #63 |
| Linux HH retry at 9 GHz | My runs: second batch (105 columns) rejected at 6.29e-10, identical on all four runs; direct solve then accepted | **Existing behaviour of main**, unchanged by #63. Note for the separate reconstruction investigation: the retry pattern differs by platform (Windows: first batch at 8–10 GHz, about 1e-12; Linux: second batch at 9 GHz, 6.3e-10) |

Merge risk from these two items: none attributable to #63. They do not change results (the retry is the designed safe path), and they occur on main.

### 2.4 All-row equilibrated error on coatings — existing, not introduced by #63

`scripts/aud63.py` repeats the audit method of the stock benchmark for any geometry: each compressed solution batch is checked on every row of an independently assembled dense matrix, and fields are compared with same-mesh dense LU. 26 cases × main, #63, combined (flags off), combined (both flags).

* Every audit number (physical, equilibrated, solution error per batch) and every field is **identical between main and #63 in 26/26 cases**.
* The equilibrated all-row error exceeds 1e-12 on main in 9 of 26 cases, and to the same digits on #63:

| Case | Kind | Unknowns | Equilibrated error (main = #63) | Field error vs dense, VV / HH |
|---|---|---|---|---|
| egg_coat | coated body | 5,801 | 1.18e-12 | 5.0e-10 / 1.4e-9 |
| egg_coat, 2 GHz | coated body | 10,454 | 1.21e-12 | 1.0e-9 / 8.4e-10 |
| egg_coat, 40 panels per wavelength | coated body | 10,454 | 1.69e-12 | 1.7e-9 / 1.0e-9 |
| n5_cw_m25l | nested lossy | 3,304 | 5.62e-12 | 8.4e-11 / 1.4e-11 |
| rt_lossy | lossy gap | 2,926 | 3.43e-12 | 9.8e-11 / 1.8e-11 |
| rt_hi | high-contrast gap | 2,932 | 2.63e-12 | 3.1e-10 / 4.2e-11 |
| d_unequal | unequal dielectrics | 2,488 | 2.30e-12 | 1.9e-10 / 1.4e-10 |
| rt_mag | magnetic gap | 2,908 | 1.84e-12 | 2.8e-11 / 2.0e-11 |
| bodies100mm | two bodies | 4,348 | 1.65e-12 | 7.9e-12 / 4.6e-12 |

* The earlier Linux record on the evidence branch reports 1.21e-12 for its coated case on both control and candidate; my coated egg gives 1.18e-12 to 1.69e-12, the same on main and #63.
* Separate existing accuracy concern (main, unchanged by #63): the coated egg's fields differ from dense LU by 0.5e-9 to 1.7e-9 of peak, well above the 1e-10 audit target, while its sampled gates pass. Other cases above 1e-10 on main: c_hi 5.0e-10, c_mag 3.7e-10, rt_hi, d_unequal, c_base 1.8e-10, slabs4 1.68e-10 (the stock audit exits 1 on main and on #63 alike).
* PEC-backed and IBC-backed coatings from the material examples stay below 1e-12 (3.6e-13, 2.1e-13).

### 2.5 Same-mesh dense references across geometry classes (63 cases)

| Check | Result |
|---|---|
| #63 compressed fields equal main bit for bit | **63/63** |
| #63 dense fields equal the dense reference bit for bit | 62/62 |
| Largest compressed-vs-dense error | 1.4e-9 (egg_coat), identical on main |
| Peak RSS, #63 / main | median 1.000, range 0.985–1.009 |

The set includes the airfoil, asymmetric magnetic and dielectric bodies, coated and nested bodies, near-gap pairs down to 5e-6, impedance sheets and bridges, P1–P3, bistatic, two frequencies, 1 and 4 workers.

### 2.6 Cutoff and RAM forecasts

`EXTENDED_CLUSTER_LIMIT` is 1024 on #63 and is recorded as 1024 in every sweep run; the diff touches no admission or forecast code. The RAM forecast behaved as designed during this review: it declined three dense solves that I had oversubscribed by running four jobs at once (see limits). Retain both, as requested.

### 2.7 Findings for PR #63

| Id | Severity | Finding |
|---|---|---|
| N63-1 | nit | Negative node id now wraps silently on the fixed-width lookup path (used to raise). Optional guard. |
| N63-2 | wording | No reproducible peak-RAM change on Linux or Windows; describe the PR as a small assembly speed-up with unchanged results. |
| E-1 | existing, not #63 | All-row equilibrated error above 1e-12 in 9 of 26 audited cases on main; coated egg fields 1e-9 from dense LU. |
| E-2 | existing, not #63 | HH reconstruction retries on main, platform dependent. |

## 3. Compatibility: #61 (updated) + #62 + #63

The three heads merge onto main without conflict (one automatic merge in `twod/operators.py`, which #61 and #63 both edit).

| Check | Flags off | Projection and direct flux on |
|---|---|---|
| Full unit suite | 164 tests OK | 164 tests OK |
| 63-case coverage vs main | bit-identical 63/63 | equals #61 flag-on bit for bit in 63/63; never worse than main by more than 2× above 1e-10 |
| All-row audits (26 cases) | identical to main | equilibrated error within 10 % of main except rt_g5e-6 (5.5e-13 → 9.5e-13); no case newly above 1e-12; no field error worse than main by more than 15 % |
| foil2 audit | 9.2e-13 / 5.3e-13 | same |
| **sheet192 audit, disk pairing actually used** (`sheet_pair: disk`, 72.4 MB scratch) | 7.79e-12 / 3.70e-12, equilibrated 1.35e-14 | identical; also identical with only projection or only direct flux, and on main and #63 |
| sheet40 audit | 1.27e-11 / 6.13e-12 | same |
| slabs4 audit | 1.68e-10 (exits 1, as on main) | 3.82e-11 (passes) |
| apart520, 4 workers | 197 s, 4,530 MiB | 29.3 s, 544 MiB, native flux confirmed, 2.47e-12 / 3.15e-12 |
| Tile fault spot checks, rotated80 in tile mode (40 faults per mode: 10 stages × 4 targets) | 36 stopped by integrity error, 4 after release (harmless, bit-identical) | same; **0 silent** |

### Recommended merge order

1. **#63** — smallest, no behaviour change, default path, already reproduced on two platforms.
2. **#62** — approved earlier at `b7e6c47`; independent of #63.
3. **#61** last — opt-in; it edits the same function as #63, so merge it after #63 and let Windows CI run on the merge result. That CI run should again show `native_flux_used: true`, because #61 ships a different DLL than main.

I tested one combination (all three on main). I did not test pairwise combinations separately.

## 4. Limits of this evidence, and my own mistakes

* **Windows and macOS: not executed.** Windows claims are from two CI runs (four job logs) and from CSV tables on the evidence branch. I did not run the evidence branch's scripts and could not inspect its raw archives; I recomputed headline numbers from the tables. The Windows field hashes cannot be compared with my Linux hashes.
* One host, one day. Sweep timing rests on two pairs. The memory conclusion ("no reliable change") is limited by a run-to-run spread of about 10 %.
* The 8 GHz pause happened once, on a machine I cannot observe. My attribution is an argument from equal CPU time and non-reproduction, not a root cause.
* Harness mistakes on my side, all corrected, none in product code:
  * my benchmark wrapper did not know the driver's new `--check-native` option; the first batch of updated-revision timing runs failed and was rerun;
  * I let two batches overlap; one process was killed for lack of memory and three timing runs were disturbed. Those three are kept under `raw/pr61_driver/disturbed_by_parallel_jobs/` and were rerun alone;
  * nine audit list lines had trailing blanks and had to be rerun; `egg_coat_ppw40` on the combined tree with flags off has no dense audit (its fields still equal main);
  * `w_d_nested_ppw160` has no dense reference (the RAM forecast declined it while four jobs ran), so only bitwise comparisons exist for it; `w_type5_two_dielectrics_ppw160` has no flag-on dense result for the same reason.
* Main's dense path was not rerun separately in the 63-case set; equality of dense results was checked between #61 (flag off) and #63.
* The attenuating fallback of #61 was exercised only by forcing table rejection.
* Fault injection on the combination is a spot check on one geometry (80 runs), not the full campaign of the previous review.
* apart520 flag-off timing is a single run.

## 5. Reproduce

Worktrees: `main`, `p61` (`9ae3730`), `p61old` (`5c1a5f0`), `p63` (`cbc136f`), `comb` (merge of the three PR heads onto main) under `SCRATCH/t/`; scripts under `SCRATCH/s/`.

```
python m611.py  SCRATCH/t/p61/tools/GHOST rotated80.geo 1.46 out.json [threads=4] [trace=1]   # M61-1, memory
python fb61.py  SCRATCH/t/p61/tools/GHOST rt_lossy.geo 1.46 out.json                         # fallback
python bx.py    SCRATCH/t/p61/tools/GHOST out.json apart520 compressed --direct --check-native --reference apart520_lu.npz
python u63.py   SCRATCH/t/p63/tools/GHOST out.json                                           # unit-level #63 (also on main)
bash   sweepall.sh ; python swsum.py SCRATCH/out/sw summary.json                             # airfoil sweep B1 A1 A2 B2
bash   trun.sh lists/l61a.txt 4 OUT ; bash trun.sh lists/l61b.txt 4 OUT ; python sum14.py OUT PREVIOUS_OUT
bash   trun.sh lists/laud2.txt 2 OUT aud63.py ; python audsum.py OUT                          # all-row audits
python scripts/benchmark_twod_asymmetric.py sheet192 audit --sheet-pair disk                  # in each tree, with/without flags
python3 -I winev.py <evidence>/results recomputed.json                                       # Windows tables
```

Folder layout: `scripts/` (everything above plus case lists), `raw/` (m611, fallback, pr61_driver, u63, sweep with raw complex fields of all four runs, coverage, audits, stock, faults, unit_suites, windows_evidence), `ci/` (pattern-selected lines of the four Windows job logs).
