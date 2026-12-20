# GHOST 2D Phase 4 — independent review

Reviewed: evidence branch `benchmarks/ghost-2d-phase4-cloud-9031e3af`, commit `2644209bf0e2dbc37618da7d3196801affd714a3`.
Product base for every run: `9031e3af37857db4cd78c330b57722d0f03885a4` in disposable worktrees (removed afterwards).
Host: Linux x86-64, 4 cores, about 15 GiB, Python 3.13, NumPy 2.4.6, SciPy 1.17.1. Windows and macOS were not run.

Everything in this folder was measured by my own scripts (`scripts/`). The kit's scripts, including `verify.py`, were read as
text and not executed; the kit's patches, its 16 mesh snapshots (`fixtures/all.json`) and `n5.geo` were used as data.
Limits were kept as published: physical error and equilibrated error at most 1e-12 per column against the original dense
rows, complex field error at most 1e-10 of the dense channel peak.

Names used below

| Name | Meaning |
|---|---|
| S | current default fit (no experiment setting) |
| W | weighted fit, patch 01 only |
| D | W plus row multiplier squared, column multiplier to the power 1.25 |
| B | W plus row multiplier squared, column multiplier to the power 1.5 |
| X | W on the tree with patches 01 and 02 (rank pilot) |
| P | W on the tree with patch 01 and the SVD alternative |

## Verdicts

| Item | Verdict | One-line reason |
|---|---|---|
| Kit integrity | Pass | ZIP hash matches; 433 of 433 inventory entries match; patch 01 hash matches |
| 02 rank pilot (X) | Correct and safe; benefit is narrow | Airfoil claim reproduced; inactive in 9 of 10 large product pairs and on the default fit |
| SVD alternative (P) | No reason to prefer | Same accuracy, 6.6% more retained memory than X on the one case where either acts |
| W alone | Not sufficient | 3,654 of 9,386 misses reproduced exactly; 503 residual misses of 722 on coatLarge P3 |
| D | Not ready | Zero misses reproduced, but margin is 6% and two of three alternative fit seeds on one mesh miss |
| B | Best of the three on the coating family; not a general fix and expensive at scale | Zero misses incl. coatLarge and 12 seed variations; +64% time and +53% peak memory on coatLarge |
| n5sk "regression" | Not caused by D or B | All arms sit about 1.5e-10 from dense in one channel; the count moves with the fit seed |

## 1. Checksums

- ZIP SHA-256 `c4dad225…57c8` equals the `.sha256` file on the branch.
- `SHA256SUMS`: 433 of 433 entries match (434 files including the inventory itself).
- `01-qr-correction-recovery.patch` hashes to `adc9357c…ba7c`, the stated control.
- All three patches apply cleanly to `9031e3af` (`git apply --check`).

## 2. Patch 02 (rank pilot) against patch 01 alone, same fit

### 2.1 Airfoil, 6 GHz, 17,060 unknowns, 361 azimuths, 4 threads

Structural figures (deterministic, identical in every repeat):

| Quantity | Kit W | Mine W | Kit X | Mine X |
|---|---|---|---|---|
| Dense far lists per polarisation | 32 | 32 | 0 | 0 |
| Retained memory, MiB | 1,020.5 | 1,020.5 | 751.5 | 751.5 |
| Coefficients queried | 59.66 M | 59,660,700 | 49.70 M | 49,695,738 |
| Rank guess entering the level | 119 | 119 | 119 | 119 |
| Last measured rank | 74 | 74 | 74 | 74 |
| Guess used for the changed pilots | – | – | 89 | 89 (5 pilots) |

Timing and peak memory, four alternating plain runs each (order X W W X X W W X, host otherwise idle):

| Quantity | W median (range) | X median (range) | Change | Kit |
|---|---|---|---|---|
| Peak RSS, MiB | 2,091 (1,976–2,149) | 1,760 (1,705–1,772) | −15.8% | −17.7% |
| Wall time, s | 102.5 (96.8–111.0) | 102.8 (100.3–108.5) | +0.3% | +2.7% |
| Assembly stage, s | 68.3 (65.3–76.2) | 72.0 (69.7–77.0) | +5.5% | +6.0% |

The memory reduction and the assembly cost are confirmed. The total-time difference is inside my run-to-run spread
(about ±7%), so I can neither confirm nor contradict "+2.7%"; it is small either way. My absolute times are higher than the
kit's because my harness adds instrumentation and a different host.

Accuracy against the dense direct solve (one dense process per polarisation, all 17,060 rows, 722 columns):

| Arm | Residual misses | Field misses | Worst physical | Worst equilibrated | Worst field | Worst dB | Worst phase, deg |
|---|---|---|---|---|---|---|---|
| W | 0 | 0 | 1.26e-14 | 1.83e-14 | 1.50e-12 | 4.7e-9 | 4.8e-8 |
| X | 0 | 0 | 3.69e-14 | 2.09e-14 | 1.57e-12 | 6.5e-9 | 3.7e-8 |
| P | 0 | 0 | 1.51e-14 | 2.11e-14 | 1.50e-12 | 5.4e-9 | 4.1e-8 |
| S | 0 | 0 | 8.77e-14 | 1.67e-13 | 2.84e-12 | 1.6e-8 | 5.8e-8 |
| D | 0 | 0 | 3.00e-14 | 1.46e-14 | 2.16e-12 | 4.8e-9 | 4.9e-8 |

X's physical error is up to five times W's and still 27 times inside the limit. The deepest sample is −64 dB (TE); the
error there is 6.5e-9 dB for X.

### 2.2 Where 02 acts and where it does not

Large product pairs, W on tree 01 against W on tree 01+02, 4 threads:

| Case | Unknowns | 02 changed a pilot | Result |
|---|---|---|---|
| Airfoil 6 GHz | 17,060 | yes | figures above |
| Airfoil 4.5 GHz | 13,006 | no | bit-identical fields |
| Airfoil 3 GHz | 8,608 | no | bit-identical |
| coatLarge P3 | 17,496 | no | bit-identical |
| Rotated layered slab, 86.4 GHz | 11,252 | no | bit-identical |
| Slab with 2e-5 gap, 86.4 GHz | 11,474 | no | bit-identical |
| Magnetic layered slab, 48 GHz | 12,176 | no | bit-identical |
| Resistive sheet, 15 GHz | 10,855 | no | bit-identical (tiled fallback in both) |
| PEC strip, 480 GHz | 12,828 | no | bit-identical |
| Coated egg, 2 GHz | 10,454 | no | bit-identical |
| Airfoil 6 GHz, default fit (S) | 17,060 | no | bit-identical; S already has 1 dense far list and 718 MiB |

So the measured benefit exists for the weighted fit on one of ten large cases, and not at all for today's default fit.
The four slab/egg cases fail the product's own acceptance gate at these frequencies (condition estimates 3.6e6 to 1.2e7)
identically in both trees; they are valid as "does 02 change anything" checks only.

### 2.3 Stress with explicit matrices (my own, `scripts/st.py`)

Explicit complex matrices of 4,096 to 12,288 unknowns behind a coefficient oracle, product constants untouched: Hankel
kernels at 2.5 to 20 points per wavelength on an arc, a thin wing, two faces 2e-4 apart and a tightly wound spiral;
a non-symmetric double-layer kernel; a non-symmetric kernel with row and column magnitudes spread over 8 and 6 decades;
exact-rank matrices (32 to 400); a full-rank random matrix; a slowly decaying kernel. 37 pairs, of which 02 changed a
pilot in 11.

| Outcome when 02 acted | Pairs | Detail |
|---|---|---|
| Less memory, same accuracy | 5 | retained −8% to −17%, queries −1% to −12% |
| 01 alone hits the storage cap, 02 completes | 3 | Hankel spiral 5 ppw, double-layer spiral 5 ppw, scaled spiral 4 ppw |
| Both hit the storage cap | 3 | in one, 02 had queried 7.9% more coefficients before giving up |
| Wrong or less accurate products | 0 | product error equal to 01 alone within 2e-13 |

Counterexamples and costs:

- Time: double-layer spiral, 6,144 unknowns, one thread, alone on the host, three repeats: 5.59 s against 4.64 s (+20%)
  for 10.8% less memory. Hankel spiral, 8,192: 10.9 s against 11.7 s (−7%) for 17% less memory.
- Wasted work before a failure that would have happened anyway: +7.9% queries (Hankel spiral, 4 ppw).
- Full-rank and exact-rank matrices of rank 150 to 400: 02 never acted; both trees did the same (wasteful) work.
- One apparent "02 fails, 01 passes" (scaled wing, 4 ppw) was the random validation rows: with the validation stream fixed
  both trees reject with one seed and both accept with another. This is a pre-existing run-to-run acceptance difference,
  independent of 02.

I did not find a case where 02 costs more than the bounded extra pilot work its design implies (at most eight lists per
level, each at most 2^20 entries), nor one where it changes accuracy.

### 2.4 SVD alternative (kept separate)

One instrumented airfoil run: 5 dense far lists, 801.2 MiB retained (kit: 801.2), 51,279,129 coefficients, peak RSS 1,891 MiB,
wall 103.3 s, accuracy as in the table above. It keeps 6.6% more than X and showed no advantage. It was not put through the
stress set and was timed once only.

## 3. W, D and B with patch 01 alone

### 3.1 Thirteen P3 coating meshes, 9,386 columns

| Arm | Meshes with no miss | Residual misses | Field misses | Either | Worst equilibrated | Worst field | Coefficients vs W | Retained vs W |
|---|---|---|---|---|---|---|---|---|
| S (default) | 0 of 13 | 9,386 | 8,556 | 9,386 | 2.70e-11 | 3.59e-9 | 0.931 | 0.978 |
| W | 1 of 13 | 3,025 | 1,353 | 3,654 | 2.19e-12 | 3.70e-10 | 1 | 1 |
| D | 13 of 13 | 0 | 0 | 0 | 3.77e-13 | 9.38e-11 | 1.054 | 1.015 |
| B | 13 of 13 | 0 | 0 | 0 | 3.32e-13 | 8.11e-11 | 1.111 | 1.018 |

The kit's W figures (3,025 / 1,353 / 3,654, one clean mesh) are reproduced exactly; my W field digests equal the kit's bit
for bit on all 13 meshes and on the three skew cases. My D and B digests differ from the kit's in the last bits (I apply
the same powers in a different order of operations) and give the same counts and the same worst values to three digits.
My matrix norms and both error formulas agree with the product's own to about 1e-15 relative.

Note the default S row: every column of this family misses the residual limit today.

### 3.2 coatLarge P3, 17,496 unknowns (not audited in the kit)

Dense direct reference per polarisation: 120 s and 10.0 GiB each; its own residuals are 7e-16 and 1e-16.

| Arm | Residual misses (TE + TM) | Field misses | Worst physical | Worst equilibrated | Worst field | Worst dB | Worst phase, deg |
|---|---|---|---|---|---|---|---|
| S | 361 + 361 | 169 | 4.2e-13 | 3.31e-11 | 1.71e-10 | 1.7e-9 | 1.4e-8 |
| W | 142 + 361 | 94 | 7.6e-13 | 3.84e-12 | 1.40e-10 | 1.2e-9 | 1.1e-8 |
| D | 0 | 0 | 7.2e-13 | 6.08e-13 | 2.21e-11 | 2.7e-10 | 1.5e-9 |
| B | 0 | 0 | 2.6e-13 | 3.43e-13 | 1.32e-11 | 1.0e-10 | 1.0e-9 |

Cost on the same case (plain repeats, host idle; W ×2, D ×2, B ×1):

| Arm | Wall s | CPU s | Peak RSS MiB | Retained MiB | Coefficients | Largest TM rank |
|---|---|---|---|---|---|---|
| W | 99.2, 99.5 | 173 | 1,910–1,920 | 831.1 | 54.72 M | 33 |
| D | 118.7, 116.7 (+18%) | 223 (+29%) | 2,407–2,515 (+29%) | 930.2 (+11.9%) | 86.58 M (+58%) | 107 |
| B | 163.1 (+64%) | 325 (+88%) | 2,939 (+53%) | 1,197.1 (+44%) | 126.79 M (+132%) | 254 |

This is the main cost counterexample: the kit's "+5.4% / +11.1% coefficients, +1.5% / +1.8% retained" holds on the 13 small
meshes and not at 17,496 unknowns, where the TM operator's rank rises from 33 to 107 (D) and 254 (B).
At this size the dense direct solve of one polarisation takes about as long as B's compressed solve of both, at five times
the memory.

### 3.3 Robustness to the fit seed (kit used one fixed seed)

The product's cross-approximation seed is fixed, so the kit's result is deterministic. Changing only that seed (three
values, random validation rows) on four meshes:

| Mesh | W runs with a miss | D runs with a miss | B runs with a miss |
|---|---|---|---|
| hN56 | 1 of 3 (245 field) | 0 of 3 | 0 of 3 |
| hN88 | 3 of 3 | 2 of 3 (109 and 188 field misses, worst 1.92e-10) | 0 of 3 |
| hN119 | 3 of 3 | 0 of 3 | 0 of 3 |
| coatHigh (120) | 3 of 3 | 0 of 3 | 0 of 3 |

D's zero is therefore a property of one seed on at least one mesh. B stayed clean in all 12 variations; its worst field
value across them was 7.7e-11, a 23% margin.

### 3.4 n5sk and other high-contrast cases

n5sk (3,298 unknowns, condition estimate 9.1e5). Residual limits pass for W, D and B; field misses are in the VV channel only.

| Run | W | D | B |
|---|---|---|---|
| 72 angles, kit seed | 23 (kit 23) | 39 (kit 38) | 50 (kit 50) |
| 361 angles, kit seed | 114 | 195 | 258 |
| 361 angles, fit seed 1 | 244 | 157 | 158 |
| 361 angles, fit seed 2 | 212 | 177 | 176 |
| 361 angles, fit seed 3 | 202 | 150 | 110 |
| Worst field, all runs | 1.4e-10 – 2.2e-10 | 1.5e-10 – 3.0e-10 | 1.5e-10 – 1.6e-10 |

Independent sensitivity checks:

- The order W < D < B at the kit seed reverses at other seeds. The "regression" is seed noise around the 1e-10 line.
- Across the nine seed runs, the mean of the compressed results differs from dense by 1.53e-10, while individual runs differ
  from that mean by 2e-11 to 7e-11 (one at 1.5e-10). All arms share one offset from dense.
- That offset is not dense rounding: re-solving dense with 2, 3 and 4 BLAS threads moves the dense VV field by at most
  2.2e-12.
- Field error divided by equilibrated error is 400 to 800 here (up to 25,000 on the egg below). With condition estimates
  near 1e6, meeting both 1e-12 residual limits does not bound the field error at 1e-10.

So the field misses on n5sk come from a part of the compressed solve that row/column fit weighting does not touch. I did
not identify which part; candidates are the near-field and direct-SVD blocks, the factorisation and the right-hand-side
compression. The kit's `attribution.csv` was not re-derived.

Other cases of my own, all arms on patch 01 alone, 722 columns each (P1 unless marked):

| Case | Unknowns | Condition | S | W | D | B |
|---|---|---|---|---|---|---|
| Coated egg | 3,558 | 1.6e6 | 362 | 51 field | 84 field | 26 field |
| Coated egg P3 | 7,200 | 3.2e6 | 710 | 441 field | 272 field | 263 field |
| Concentric, core eps 400 | 3,072 | 1.6e5 | 722 | 361 residual | 0 | 0 |
| Nested dielectric, lossy magnetic | 3,304 | 1.1e5 | 361 | 0 | 0 | 0 |
| coatSkew P3 | 4,500 | 2.3e4 | 722 | 48 residual | 0 | 0 |
| coatSkew P2 0.8 GHz | 3,006 | 1.2e4 | 361 | 0 | 0 | 0 |
| coatSkewHigh 1.35 GHz | 1,886 | 3.6e5 | 722 | 0 | 0 | 0 |
| Magnetic slab; rotated slab; gap slab; C-shape; sheet; PEC; tilted (P1 and P3, 12 runs) | 1,614–12,645 | 3e2–8e5 | 0–147 | 0 | 0 | 0 |

Counts are columns missing either limit. On the coated egg no arm meets the field limit (worst 2.0e-10 to 1.6e-9) while
all three meet both residual limits. On the concentric case D and B remove the residual misses but store 16 far lists
densely and retain 60% and 63% more (136.7 → 218.7 / 223.3 MiB); on n5sk they retain 16% and 42% more.

## 4. Phase, magnitude, deep nulls, analytical accuracy

Against dense, samples within 80 dB of the channel peak:

| Set | Arm | Worst magnitude error, dB | Worst phase error, deg |
|---|---|---|---|
| 13 coating meshes | S / W / D / B | 1.7e-7 / 8.0e-9 / 2.4e-9 / 1.5e-9 | 1.1e-6 / 5.2e-8 / 2.8e-8 / 1.4e-8 |
| coatLarge P3 | S / W / D / B | 1.7e-9 / 1.2e-9 / 2.7e-10 / 1.0e-10 | 1.4e-8 / 1.1e-8 / 1.5e-9 / 1.0e-9 |
| n5sk, all seeds | W / D / B | 9.9e-9 / 1.1e-8 / 8.7e-9 | 5.3e-8 / 5.0e-8 / 4.4e-8 |
| Coated egg P3 | S / W / D / B | 5.4e-7 / 2.2e-7 / 1.3e-7 / 1.3e-7 | 2.3e-6 / 1.6e-6 / 1.2e-6 / 1.4e-6 |
| Airfoil 6 GHz | W / X / P | 4.7e-9 / 6.5e-9 / 5.4e-9 | 4.8e-8 / 3.7e-8 / 4.1e-8 |

Every arm, including the default, is at least 4 times inside the engineering limits (1e-5 dB, 1e-5 degrees) everywhere I
measured (worst: default fit on n5sk, 2.4e-6 degrees; W, D and B are at least 6 times inside). Where W, D or B miss the
1e-10 complex limit they miss it by at most a factor of 16; the default fit by up to about 100.

Deep nulls: the coating family has none (deepest sample −15.6 dB), so it says nothing about nulls. Deepest samples in my
set: PEC strip −67 dB, airfoil −64 dB, rotated slab −55 dB, gap slab −54 dB, tilted −53 dB. At those samples the errors
stay at the same level as elsewhere (airfoil at −64 dB: 4.2e-9 dB for W, 6.5e-9 dB for X). No sample in any run was more
than 80 dB below its peak, so behaviour below −80 dB is untested.

Analytical accuracy (two concentric cylinders, radius 0.1 and 0.045, shell 3.4 − 0.08j, core 400, 1 GHz, 768 sides, P1)
against my own series:

| Solver | E-parallel: magnitude dB / phase deg | H-parallel: magnitude dB / phase deg | Distance to dense |
|---|---|---|---|
| Dense | 5.8e-4 / 2.0e-3 | 1.2e-4 / 4.7e-3 | – |
| S | same to 4 digits | same | 5.8e-10 |
| W | same | same | 4.6e-11 |
| D | same | same | 7.6e-12 |
| B | same | same | 5.2e-12 |

Discretisation error (about 8e-5 relative) is six orders above any difference between arms. None of the fits changes
analytical accuracy; the limits under review measure agreement with the dense solve of the same mesh, not physical accuracy.

## 5. Limitations of this review

- One Linux host; no Windows or macOS run.
- Total-time resolution is about ±7%; the airfoil "+2.7%" is below it. B on coatLarge was timed once plain (plus one
  instrumented run that agrees).
- The small-mesh grids ran three at a time and their wall times are not reported. Only the airfoil, coatLarge and the
  three-repeat stress timings ran alone.
- 02 acted in one product case. Its product-level accuracy evidence is that single case plus the synthetic matrices.
- The seed study covers four of the thirteen meshes with three seeds, and n5sk. It changes a seed the product keeps fixed.
- D and B were applied by an in-memory hook in my harness (same formula as the kit's `experiments.py`, different rounding);
  the kit's own hook was not executed.
- I did not find the source of the common 1.5e-10 offset on n5sk.
- coatLarge was run at P3 only; coatSkew, coatSkewHigh and coatLarge are the only kit snapshots beyond the 13 meshes that
  I ran.
- Row-wise (componentwise) residuals were computed for systems up to 12,645 unknowns and skipped on the two 17k cases,
  where physical and equilibrated errors over all rows are reported.
- A memory kill during an overlap of background jobs removed one dense audit (C-shape P3); it was re-run alone. The first
  airfoil TM audit used a wrong pairing key and is kept in the raw data as `air-TM-lu-wrongkey.json`; the reported one is
  the re-run.

## 6. Suggested next steps

1. Decide the fit first. 02 only matters once a weighted fit is on; with the default fit it is inert in everything measured.
2. If a weighted variant is adopted, prefer B's behaviour over D's on accuracy, but do not adopt either with fixed powers
   before the cost growth at 17k unknowns (TM rank 33 → 254) is understood and bounded.
3. Add a fit-seed variation (three seeds on hN88 is enough to expose D) to the acceptance evidence.
4. Treat n5sk and the coated egg as a separate problem: find the shared 1.5e-10 component before judging any fit by the
   1e-10 field limit there.
5. Add at least one case with a null below −80 dB before drawing conclusions about deep nulls.

## 7. Files

- `scripts/p4.py` – one solve per process; saves every solution block; dense runs audit saved blocks with my own formulas.
- `scripts/grun.sh`, `l1.txt`, `l23.txt`, `l3b.txt`, `lbig.txt`, `lbig2.txt`, `lbig3.txt` – run lists (paths shortened).
- `scripts/cmp4.py`, `agg4.py`, `cmpbig.py` – comparison tables. `scripts/cser.py`, `cc.py` – series check.
- `scripts/st.py`, `st2.py`, `strun.sh`, `strun2.sh` – explicit-matrix stress.
- `results/` – tables behind every number above (`agg_g.txt`, `cmp_g*.txt`, `cmp_big_*.txt`, `large_runs.txt`,
  `stress.txt`, `cc400_series.txt`) and their JSON.
- `raw/json.tar.xz` – every run record with per-column errors; `raw/fields.tar.xz` – complex fields per run.
- `geo/` – my geometry files (`n5_kit.geo` is a copy of the kit's `n5.geo`).

Reproduce (paths are placeholders): create worktrees of `9031e3af` with patch 01, 01+02 and 01+SVD, extract the kit for
`fixtures/all.json`, then `bash scripts/grun.sh scripts/l1.txt 3 OUT/g`, `python3 scripts/cmp4.py OUT/g KIT/raw`,
`python3 scripts/agg4.py OUT/cmp_g.json`; large runs with `bash scripts/grun.sh scripts/lbig.txt 1 OUT/big` and
`python3 scripts/cmpbig.py OUT/big cl` (or `air`); stress with `bash scripts/strun.sh OUT/st CASE...`.
