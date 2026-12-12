# Independent engineering review — GHOST 2D `ghost-2d/accuracy-and-efficiency`

| | |
|---|---|
| Baseline | `main` @ `6a1e8a5af4982c1942a7472cff0f82a1ed533bf7` |
| Reviewed | `ghost-2d/accuracy-and-efficiency` @ `1431a4d55a589d08a44d44d1cc3eb71ede2f332a` (7 commits, 41 files, +3244/−354 — verified) |
| Host | Linux x86-64, 4 cores, ~15 GiB RAM, Python 3.13, NumPy 2.4.6, SciPy 1.17.1 |
| Windows / macOS | **Not tested** (no such machine available) |
| Product code modified | None. Both trees were checked out as detached scratch worktrees. |

## 1. Decision

**APPROVE WITH CONDITIONS.**

No correctness regression was found. Physics, polarisation mapping, normalisation and phase agree with
independent analytic series on both branches, and dense results on the branch equal main to rounding.
The branch is 1.1–1.3× faster up to ~9,000 unknowns (2× for mixed sheet + conductor) with 5–15 % less
peak memory in the compressed backend.

Two things must be dealt with before merging:

1. **The last commit (`1431a4d`) makes large compressed problems slower and heavier** (F1): at 15,322
   unknowns it adds 34 % run time and 47 % peak memory relative to its own parent commit, and gives no
   measurable benefit at 7,886 unknowns. Drop or fix that commit.
2. **The new Windows `ghost_far.dll` cannot be produced by the repository's build script and was not
   exercised by anyone independent** (F3). Run the 53-test suite and one benchmark on Windows, and make
   the build reproducible.

One pre-existing weakness (not introduced by the branch) deserves a prompt follow-up: the compressed
solver's acceptance test only looks at about 1–3 % of matrix rows and can accept a badly wrong operator
(F2).

## 2. Findings

| ID | Severity | Introduced by | Summary | Before merge? |
|---|---|---|---|---|
| F1 | High | branch (`1431a4d`) | Compressed build slower and +47 % peak memory at 15k unknowns; no gain at 8k | **Yes** |
| F2 | High | pre-existing | Compressed acceptance blind outside the sample rows; 6.7 % field error accepted under fault injection | Follow-up (soon) |
| F3 | Medium | branch (`0c06a4a`) | Windows `ghost_far.dll` built with a toolchain `build.py` cannot reproduce; untested here | **Yes** |
| F4 | Medium | branch (`0c06a4a`) | Separation-grouped far quadrature: no measurable speed-up, extra code path | Deferrable |
| F5 | Medium | pre-existing | Compressed mixed sheet + PEC uses a different, worse-conditioned formulation than dense (8e-5 field difference) | Deferrable |
| F6 | Low | both | Full-row backward error sits at / slightly above the 1e-12 limit in some accepted solves | Deferrable |
| F7 | Low | branch | Bistatic export metadata / history text changed (data arrays identical) | Deferrable (document) |
| F8 | Low | pre-existing | No acceptance gate covers geometry-faceting error | Deferrable |
| F9 | Low | branch | No P2/P3 or P3-assembly speed-up; main has no test folder, so the 53 tests cannot be run against the baseline | Informational |

No finding is classified Critical.

### F1 — High — last commit regresses large compressed solves

*Where:* `tools/GHOST/ghost_backend/compressed/hmatrix.py`, `cross_approximation` (lines 475–670), the
sample-reuse additions of commit `1431a4d`: the per-list `known` column dictionaries, `fetch_rows`
(lines 517–533) and `fetch_columns` (535–548), which copy cached columns one at a time in Python and hold
a second full copy of every fetched block.

*Evidence* (kite PEC, 24 GHz, 15,322 unknowns, P1, compressed, 1 thread, same machine state):

| Revision | Total s | Peak RSS MiB | `operators` s | `hmatrix_assembly` s |
|---|---|---|---|---|
| main `6a1e8a5` | 232.7 / 225.9 | 1691 / 1707 | 144–145 | 193–194 |
| `e2a75db` (before compression changes) | 226.0 | 1694 | 141.5 | 187.9 |
| `1f49cc8` | 241.0 | 1658 | 147.8 | 204.7 |
| `0c06a4a` (parent of head) | **179.9** | **1642** | 84.8 | 141.3 |
| head `1431a4d` | 240.9 / 240.3 / 233.7 | 2416 / 2413 / 2434 | 98–99 | 201–203 |

(An earlier pair, before a container restart that changed machine speed: main 166.4 s / 1696 MiB, head
189.3 s / 2434 MiB — same direction.) At 12 GHz (7,886 unknowns) head and its parent are
indistinguishable: 53.9 / 51.5 s vs 52.5 / 52.8 s, 634 MiB both. Field results are unaffected (head vs main
2.6e-12 at 24 GHz). Forcing `ETA = 1.0` at head did not change time or memory (I did not verify the override
reached every use, so treat that as weak evidence).

*Reproduce:* `scripts/rv_run.py <tree>/tools/GHOST geo/kite_pec.geo 24 meters compressed out.npz` for each
revision; raw rows in `raw/bisect24.log`, `raw/batchT.log`, `raw/prof24.log`.

*Action:* remove `1431a4d` from the merge, or rework the cache (one preallocated column array per list,
vectorised gathers, no duplicate `fetched` block, bypass for long lists) and show a gain at ≥15k unknowns.
With that commit removed the branch would be ~1.26× faster than main at 15k with slightly lower peak memory.

### F2 — High (pre-existing) — compressed acceptance cannot see errors outside the sample rows

*Where:* `compressed/hmatrix.py` `_sample` (lines 930–945: one fixed middle row per leaf, minimum 64,
byte-capped) and line 1013; `compressed/hmatrix_factor.py` `sampled_errors` / `inverse` (lines 253–311).
The residual is measured against the *compressed* operator; the only exact information is those rows
(128 of 15,322 at 24 GHz, 7 of 291 rows of the block I attacked).

*Evidence:* after assembly I scaled the non-sample rows of the largest far block by (1+ε):

| ε | Field error vs dense | Accepted? | Sampled backward error |
|---|---|---|---|
| 1e-6 | 7e-7 | yes | ~1e-13 |
| 1e-3 | 7e-4 (0.01 dB) | yes | ~1e-13 |
| 0.1 | 6.7 % (0.94 dB) | yes, strict quality gate passes | ~1e-13 |
| 0.1, one row only | 1e-3 | yes | ~1e-13 |
| 1e-3, all rows incl. sample rows | — | rejected (2.1e-5) | — |

Main behaves identically (6.8 %, accepted). No natural occurrence was seen: 16 full-row audits on the branch
gave 8e-14 … 1.0e-12. But the branch leans harder on the unverified part (wider admissibility `ETA` 1.0 → 2.25
at line 43, batched cross approximation, looser `svd_fraction`), so the only protection for 97–99 % of rows is
the six random probes inside the cross approximation.

*Reproduce:* `scripts/inject.py` (see header for arguments).

*Action:* draw the check rows at random (fresh per build and per rebuild), stratified one or more per leaf and
weighted toward block edges, and state the miss probability in the diagnostics; add the fault injection as a
regression test. A cheap stronger option: a few random-vector products against exact rows of each far block.

### F3 — Medium — Windows far-kernel library not reproducible, not independently tested

*Where:* `twod/assembly/native/ghost_far.dll` and its manifest (commit `0c06a4a`); `native/build.py`
lines 35–40 and 102–103.

*Evidence:* file hashes match the manifests, but the DLL identifies as built by Zig 0.13 `cc`
(`x86_64-windows-gnu`, different linker version and UCRT imports than the other, unchanged DLLs), while
`build.py` only knows `cc`/`gcc`/`clang` and MSYS2 gcc paths. The Linux `.so` was rebuilt with runtime CPU
dispatch and an AVX path; on Linux the AVX path is validated end-to-end (branch dense = main dense to
1e-16–1e-14, and main has only the scalar path). The Windows binary could not be loaded here.

*Action:* either teach `build.py` the Zig recipe or rebuild with the documented toolchain; run
`python -m unittest discover -s tests -v` and `scripts/benchmark_twod_asymmetric.py foil2 audit` on Windows,
including one machine without AVX if such hardware is supported.

### F4 — Medium — separation-grouped far quadrature gives no measurable gain

*Where:* `twod/operators.py` `_far_order_masks` (line 2152) and its use at line 3359.

*Evidence:* with grouping forced off on the branch, the solution changes by ≤4e-14 and total time is unchanged
within noise: kite 5.5 vs 5.4 s, airfoil 12.34 vs 12.47 s, kite dielectric P2 78.1 vs 76.9 s. It triggers on every
tile at P1, 26 of 211 tiles at P2, never at P3. The assembly speed-up of the branch (operator stage −30 to −40 %)
therefore comes from the vectorised kernel, not from grouping.

*Reproduce:* `scripts/masks.py`. *Action:* show a benefit on a case of the author's choosing or remove it.

### F5 — Medium (pre-existing) — compressed mixed sheet + PEC differs from dense

`twod/formulations/sheet.py`: the dense path now uses `_combined_matrix` (lines 50–84, condition ~1.1e3);
the compressed path keeps a single-potential form (condition 9.8e4). Compressed vs dense differ by 8.3e-5
(VV) / 1.3e-6 (HH) on both branches, and near interior resonances the compressed condition estimate reaches
2e6–5e7 (the gate does flag it; field difference stays ~2.6e-7). Action: carry the combined form into the
compressed path. The dense change itself is a clear win: 72.9 → 35.4 s and 1209 → 954 MiB on the two-loop,
two-sheet case with fields equal to 1e-14.

### F6 — Low — accepted solves at the edge of the stated limit

Full-row backward error of accepted compressed solves: coated circle 1.006e-12 (limit 1e-12, exceeded by 0.6 %
while the sampled value passes), comb P2 9.8e-13; the 24 GHz build reports a sampled row error of 1.8–1.9e-12
against `TOLERANCE = 1e-12` (allowed by `OPERATOR_ERROR_LIMIT = 1e-11`, lines 46–48). Field errors are
≤2.5e-10, so this is harmless today; it shows the margin is nil and that sampled ≠ full (links to F2).

### F7 — Low — export text/metadata changes

Monostatic and bistatic `.grim` data arrays are equal between branches (≤8e-14) and branch files load with
`load_dataset`. Differences: `history` prints `theta_inc_deg=0.0` instead of `0`; bistatic per-incidence
`solver_metadata_json` is smaller (format 2). The branch also fixes a main defect: two incidences that round to
the same name (90 and 90.0000004) made main fail with a duplicate target. Action: note the format change for
downstream readers.

### F8 — Low (pre-existing) — gates do not cover faceting error

Circles drawn with 126 / 252 / 504 chords: field error 1.4e-3 / 3.5e-4 / 8.8e-5 (PEC), identical for P1 and P2,
up to 0.039 dB, all gates pass. The branch adds a report note; no numeric check exists.

### F9 — informational

P2 and P3 dense runs are unchanged in speed (kite P2 38.0 vs 38.4 s). A coated egg with ε = 9−1.5j, μ = 2.5−1.2j
fails the condition gate on both branches (2.8e6–5.8e6) — correct behaviour, not a defect.

## 3. Mathematical and numerical assessment

| Check | Result |
|---|---|
| Analytic cylinder series (independent code, `scripts/mie.py`): PEC, impedance 150+80j Ω, dielectric 4−0.5j, magnetic dielectric, coated PEC; ka ≈ 12.6, bistatic, both polarisations | Both branches within 0.0005 dB; complex pattern mismatch 2e-6–1.6e-5 with one fixed factor (−4j) in every case |
| Dense branch vs dense main, 20+ cases (circles, airfoil, kite PEC/impedance/dielectric, wedge, two bodies 1 mm apart, thin sliver, sheet, sheet + PEC, coated, P2, P3, bistatic) | 1e-16–1e-14 relative to peak; 7e-12 for a case with condition 2.8e6 |
| Compressed vs dense | 1e-13–4e-12 on both branches for well-conditioned cases |
| Interior-resonance scans (41 frequencies within ±3e-5 of two resonances) | Dense condition ≤1343, passes; compressed mixed case is flagged, not silent |
| Plane-wave moment shortcut (`_short_panel_moments`) | Matches 200-point quadrature to 8e-15 for P2/P3, kL from 1e-9 to 40 |
| Reflection split (`linalg/mirror.py`) | Used on symmetric ellipse (3200, 3400 unknowns): equals full LU to 3e-13, factorisation 2.3 → 0.82 s; a 1e-9 geometry perturbation is correctly declined |
| Thread invariance (compressed, 1 vs 3 threads, repeat) | Bitwise identical fields |
| Branch's own audits (`foil2`, `trap`, `step`) | 3.2e-13, 7.9e-14, 1.8e-13 |
| My full-row audits, 13 further cases up to 7,886 unknowns | 1.1e-13 … 1.0e-12 |
| Branch regression suite | 53 tests, all pass, 34 s |

## 4. Benchmarks (single thread unless `_t4`; median with min–max; alternating order)

Field `op/inv` = retained compressed operator / inverse storage. Dense storage is N²·16 bytes on both branches.

| case | unknowns | method | n | main s (min-max) | branch s (min-max) | speedup | main peak MiB | branch peak MiB | main op/inv MiB | branch op/inv MiB |
|---|---|---|---|---|---|---|---|---|---|---|
| egg2_1.0 | 3843 | compressed | 2/2 | 20.5 (20.5-20.5) | 15.4 (15.2-15.6) | 1.33x | 314 | 285 | 136/68 | 107/68 |
| egg2_1.0 | 3843 | dense | 2/2 | 14.8 (14.7-15.0) | 12.6 (12.5-12.7) | 1.18x | 820 | 820 | 0/0 | 0/0 |
| egg2_2.0 | 6125 | compressed | 2/2 | 34.5 (33.9-35.2) | 28.6 (27.0-30.2) | 1.21x | 494 | 434 | 264/121 | 199/122 |
| egg2_2.0 | 6125 | dense | 2/2 | 35.6 (35.4-35.8) | 32.7 (32.6-32.7) | 1.09x | 1886 | 1885 | 0/0 | 0/0 |
| egg2_3.0 | 9133 | compressed | 2/2 | 55.3 (54.7-55.9) | 43.6 (43.1-44.0) | 1.27x | 711 | 628 | 407/198 | 325/199 |
| egg2_3.0 | 9133 | dense | 2/2 | 86.9 (83.9-89.9) | 77.4 (76.9-77.9) | 1.12x | 4015 | 4016 | 0/0 | 0/0 |
| foil_1.35 | 4156 | compressed | 2/2 | 19.0 (19.0-19.0) | 16.7 (16.3-17.1) | 1.14x | 361 | 318 | 172/79 | 127/80 |
| foil_1.35 | 4156 | dense | 2/2 | 17.9 (17.6-18.3) | 14.0 (13.7-14.4) | 1.28x | 940 | 940 | 0/0 | 0/0 |
| foil_2.7 | 7850 | compressed | 2/2 | 42.2 (41.5-42.9) | 33.8 (32.9-34.7) | 1.25x | 598 | 546 | 322/163 | 267/164 |
| foil_2.7 | 7850 | dense | 2/2 | 61.2 (60.5-61.9) | 54.2 (53.6-54.8) | 1.13x | 3016 | 3010 | 0/0 | 0/0 |
| kite_12 | 7886 | compressed | 3/3 | 56.6 (55.2-60.2) | 42.8 (41.4-44.5) | 1.32x | 683 | 638 | 371/226 | 321/226 |
| kite_12 | 7886 | dense | 3/3 | 72.0 (68.1-78.5) | 59.7 (56.4-65.7) | 1.21x | 3048 | 3048 | 0/0 | 0/0 |
| kite_12_t4 | 7886 | compressed | 2/2 | 38.7 (38.5-38.9) | 30.4 (30.1-30.8) | 1.27x | 844 | 880 | 371/226 | 321/226 |
| kite_12_t4 | 7886 | dense | 2/2 | 30.0 (29.9-30.1) | 26.4 (25.8-26.9) | 1.14x | 3066 | 3070 | 0/0 | 0/0 |
| kite_24 | 15322 | compressed | 2/2 | 199.6 (166.4-232.7) | 240.6 (240.3-240.9) | 0.83x | 1694 | 2414 | 990/705 | 893/706 |
| kite_3 | 2322 | compressed | 3/3 | 8.6 (7.9-9.1) | 6.7 (6.1-6.7) | 1.29x | 212 | 195 | 68/31 | 52/31 |
| kite_3 | 2322 | dense | 3/3 | 6.5 (6.0-6.7) | 5.1 (4.3-5.3) | 1.27x | 378 | 378 | 0/0 | 0/0 |
| kite_6 | 4206 | compressed | 3/3 | 21.0 (20.2-22.9) | 15.8 (14.7-17.8) | 1.33x | 348 | 311 | 156/78 | 120/78 |
| kite_6 | 4206 | dense | 3/3 | 19.3 (18.6-19.9) | 15.6 (14.3-16.3) | 1.23x | 963 | 964 | 0/0 | 0/0 |
| kitep2 | 5736 | compressed | 2/2 | 32.6 (32.0-33.1) | 31.5 (31.5-31.6) | 1.03x | 424 | 393 | 187/94 | 156/95 |
| kitep2 | 5736 | dense | 2/2 | 38.0 (37.5-38.5) | 38.4 (37.9-38.9) | 0.99x | 1702 | 1702 | 0/0 | 0/0 |
| mixed2 | 5042 | dense | 2/2 | 72.9 (71.9-73.8) | 35.4 (34.7-36.2) | 2.06x | 1209 | 954 | 0/0 | 0/0 |

Notes: `kite_24` main mixes one run before and one after a container restart that slowed the machine by ~1.4×;
compare like with like using the table in F1. `egg2_3.0` fails the condition gate (1.3e6) on both branches.
Compression ratio at 24 GHz: retained operator 893 MiB (branch) / 990 MiB (main) against 3,582 MiB dense per
polarisation pair, i.e. 4.0× / 3.6×. Residuals are 7e-16–1e-15 everywhere and equal between branches.

Where the time goes (branch): dense P1 at 7,886 unknowns — LU 48 %, operator assembly 35 %, right-hand sides 13 %;
compressed — operator evaluation inside the build 53–65 %, inverse build ~11 %.

## 5. Unnecessary complexity

* Commit `1431a4d` (F1) — complexity with negative return at scale.
* Separation grouping (F4) — no measured return.
* Reflection split — works and is safe, but applies only to mirror-symmetric bodies ≥3072 unknowns; the handoff
  itself rates symmetry as low priority. Keep only if someone needs it.

## 6. Further opportunities (ordered by the handoff's priorities)

1. Randomised, stratified exact-row checking with reported coverage (F2).
2. Use the combined-field form in the compressed mixed sheet + PEC path (F5).
3. Dense LU dominates above ~6k unknowns and dense peak memory is N²·16 B plus copies (3.0 GiB at 7,886); the
   compressed backend already wins on memory from ~2k unknowns and on time from ~8k — consider lowering the
   automatic switch-over once F1/F2 are settled.
4. Kernel evaluation is still more than half of the compressed build; nested (shared) bases across levels would
   cut repeated evaluations of the same coefficients. Measure before committing.
5. No P2/P3 assembly gain yet; the vector kernel path is P1-shaped (`degree == 12` strip only).

## 7. Not verified

Windows and macOS anything; GPU paths; body-of-revolution solver; problems above 15,322 unknowns (a 31k run
was dropped after a container restart); checkpoint resume across versions (code read only);
`dense_memory.forecast` batch narrowing under real memory pressure; AVX vs scalar on a non-AVX CPU (covered
indirectly through main); cause of F1 inside the commit is inferred from reading, only the commit is proven.

## 8. Reproduce

```
S=<scratch>; git worktree add -f --detach $S/main 6a1e8a5; git worktree add -f --detach $S/dev 1431a4d
python scripts/mkgeo.py                      # test geometries (copies in geo/)
python scripts/rv_run.py $S/dev/tools/GHOST geo/kite_pec.geo 12 meters compressed out.npz
python scripts/cmp.py a.npz b.npz            # field difference
python scripts/vs_mie.py ...                 # analytic comparison
python scripts/inject.py ...                 # fault injection (F2)
python scripts/masks.py ...                  # grouping on/off (F4)
bash scripts/batchT.sh $S                    # timing table (remove the 48 GHz and 20 GHz dense lines on 16 GiB)
python scripts/tabT.py raw/batchT.log
```

Raw data: `raw/*.log`, `raw/json/*.json` (one per run: seconds, peak memory, stages, condition, residual,
compression statistics).
