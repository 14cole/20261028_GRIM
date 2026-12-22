# G2D-0060 · Opus · Repaired far construction

**Recommendation: do not promote. Keep the revision as research, and do not retire it yet.**

The circle that failed in 0055 now solves, memory growth on the thin coating is gone, and every field and backward error passes.
Median wall time over the seven frozen cases is 15.7% lower. The revision still misses my frozen decision rule, because one case is
7.2% slower and the limit was 5%. The original 0055 stop rule also fails again, now on six of nine cases.

## Decision rule, fixed in `FREEZE.md` before timing

| Requirement | Result | |
|---|---|---|
| No system fails that stock solves | None did | pass |
| Field error at most 1e-10 | Worst 5.0e-11 | pass |
| Backward error at most 1e-12, all rows and columns | Worst 1.4e-13 on six systems | pass |
| Median wall at least 15% lower on the seven cases | 15.7% lower | pass, narrowly |
| No case more than 5% slower | `strips` +7.2%, slower in all three pairs | **miss** |
| Median peak at most +5%, no case above +10% | Median -2.2%, worst +5.3% (`ember`) | pass |
| Original stop rule: far construction at most 40% of stock | Six of nine above it, worst 69% | **miss** |

## Seven frozen cases

Automatic selection, 4 threads, 361 angles, VV and HH, three alternating fresh pairs, one process at a time. Medians.

| Case | Unknowns | Wall s, stock to revision | Change (range over pairs) | Peak MiB | Change |
|---|---:|---|---|---|---:|
| insert | 12,654 | 54.3 to 43.3 | -20.3% (-24.3 to -19.3) | 1427 to 1389 | -2.7% |
| loose | 12,544 | 59.8 to 45.4 | -24.1% (-24.1 to -22.9) | 908 to 888 | -2.2% |
| strips | 12,640 | 34.6 to 37.1 | **+7.2%** (+6.3 to +10.7) | 962 to 876 | -8.9% |
| foil | 12,698 | 60.1 to 53.3 | -11.3% (-12.0 to -10.0) | 1365 to 1364 | -0.1% |
| whorl | 12,960 | 53.0 to 44.7 | -15.7% (-25.3 to -15.7) | 1438 to 1373 | -4.5% |
| ember | 13,120 | 35.6 to 32.8 | -7.9% (-8.0 to -5.2) | 1187 to 1250 | +5.3% |
| nestle | 19,037 | 128.8 to 86.8 | -32.6% (-35.3 to -32.0) | 2377 to 2329 | -2.0% |

**Why `strips` is slower.** TE and TM are assembled separately on this shape, so every basis is built twice: 512 leaf-level bases for
128 leaves. Stock's far ranks there are only about 10, so there is little sampling to save. The doubled work is counted; that it accounts for the whole slowdown is my inference. Limiting the basis stage to one BLAS thread
changed nothing, so thread overhead is not the cause.

## New shapes

Written before the freeze and first run on stock only. Same method.

| Case | Unknowns | Wall s | Change | Peak MiB | Change |
|---|---:|---|---:|---|---:|
| sliver, thin coated conductor | 12,120 | 53.7 to 43.1 | -19.7% | 1398 to 1406 | +0.6% |
| onion, three layers | 12,480 | 78.0 to 52.9 | -32.2% | 1748 to 1739 | -0.5% |
| comb, slotted conductor | 11,473 | 53.4 to 43.7 | -18.2% | 1331 to 1256 | -5.6% |
| disc, uniform circle | 12,544 | 153.6 to 30.6 | -80.1% | 4179 to 1212 | -71.0% |
| blades, two close plates | | No result | | No result | |

- **`disc` is not evidence of a general speedup.** All 64 of stock's calibration rows fall on the weaker equation, which gives a
  reference norm of 0.045 against 0.91 on the validation rows. Stock then works to a tolerance about 20 times too tight. Leave
  this case out of any summary. Without it the new shapes range from -18% to -32%.
- **`blades` fails in both versions**, all six runs: condition estimate 1.57e6 against the 1e6 limit. I did not resize it. Its smaller
  version solves in both, and stock misses the field limit there.

## Field accuracy against dense, same mesh

Largest complex error over 361 angles, relative to each channel's peak. TM / TE. Bold values miss 1e-10.

| Case | Stock | Revision |
|---|---|---|
| insert | **1.1e-10** / **1.6e-10** | 1.4e-11 / 9.5e-12 |
| loose | 4.9e-12 / 9.4e-11 | 2.0e-12 / 6.6e-12 |
| strips | 5.2e-12 / 3.4e-14 | 4.4e-12 / 2.1e-14 |
| foil | 2.0e-12 / 3.0e-12 | 2.3e-13 / 3.2e-12 |
| whorl | 2.5e-12 / 5.9e-14 | 2.3e-12 / 8.5e-14 |
| ember | 3.9e-11 / 2.7e-11 | 1.2e-12 / 6.9e-13 |
| nestle | **4.3e-10** / **2.1e-10** | 9.6e-12 / 8.4e-12 |
| sliver | **3.4e-10** / **2.5e-09** | 4.2e-11 / 5.0e-11 |
| onion | 6.9e-11 / 7.3e-11 | 4.7e-12 / 4.7e-12 |
| comb | 2.9e-12 / 1.2e-12 | 8.5e-13 / 4.1e-13 |
| disc | 2.7e-13 / 2.1e-13 | 1.6e-12 / 1.8e-12 |

Stock misses 1e-10 on `insert`, `nestle` and `sliver` here, and on small `sliver` (1.1e-10) and small `blades` (2.4e-10).
The revision has no miss, including the 21-shape panel (worst 2.6e-11) and the five small new shapes (worst 1.3e-11).
By worst channel it is less accurate than stock on `disc`, where stock over-resolves, and level with it on `foil`.

**Matched accuracy, kept separate.** Stock with a 3 times tighter tolerance takes 61.5 s on `insert` and 190.3 s on `nestle`. The
revision is 32.5% and 54.5% faster than that. The tighter stock is still less accurate than the revision on both, and still
misses on `nestle` (2.0e-10).

## Far construction, the original stop rule

One thread, four pinned lanes, three alternating pairs: the 0055 method. Assembly minus near and validation coefficients.

| | whorl | loose | strips | ember | notch | insert | magnet | nestle | foil |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Share of stock | 36% | 37% | 39% | 42% | 42% | 45% | 47% | 54% | 69% |

This stays a recorded negative, even though total time improves on all nine (15% to 25%). Peaks in this set are 0% to 3.8% higher.

## Failure handling

**The 12,800-unknown circle.** The nested operator is rejected at the gate (2.7e-11 against 1e-11), the solver returns once to stock
sampling, and that passes at 9.0e-12. The failure is recovered, not removed: this system gets no benefit and pays for the attempt.

| Dielectric circle | Wall s, stock to revision | Peak MiB | Error against the series |
|---|---|---|---|
| 12,800 unknowns, returned to sampling | 330 to 356 (+8%), 21 s of it abandoned work | 3846 to 3872 | 3.7e-9 dB, same as stock |
| 9,600 unknowns, nested accepted | 25 to 22 | 500 to 515 | 8.7e-9 dB, same as stock |

One run each, 1 thread, all four started together, so these times are indicative and not part of the frozen timing set.

- One bounded return: a numerical rejection or storage refusal releases the nested operator and runs stock sampling once.
  Fields are then bit-identical to stock sampling in the tests. Integrity failures and cancellation propagate without a retry.
- 13 of 13 failure-mode tests pass on the exact frozen file, including a real gate failure, a real storage cap, sheets, cancellation and
  "only once". All 21 existing 2D modules pass.
- No large timed case other than the circle needed the return.

## Evidence scope

| Kind | Coverage |
|---|---|
| Sampled operator rows | Every solve, stock's own gate |
| All rows, all 361 columns | insert, nestle, whorl, foil, sliver and disc at 8,700 to 9,532 unknowns. Physical and equilibrated errors at most 1.4e-13 |
| Dense field | The 11 large cases above and 26 smaller shapes. The two circles over 9,000 unknowns use the series instead |
| Series, conducting and dielectric circles to 2,400 unknowns | Same dB error as stock to the printed digits, falling with refinement |
| Reciprocity | insert, nestle, sliver, blades: same as stock to the printed digits, 1.6e-6 to 3e-5 |
| Power balance | comb and a 3,200-unknown circle: same as stock, 6e-6 or better |
| Repeatability | Condition estimates identical over all repeats in both versions |

Discretization sets the size of the reciprocity and power-balance values, so they show agreement with stock and not solver precision.

## What changed since 0055

1. The bounded return described above. In 0055, a wave expansion out of range during construction was not caught at all.
2. Truncation stops at the rounding floor. `foil`'s extra 280 MiB was stored rounding noise.
3. Extra near blocks that stock would compress are stored as low rank from coefficients already computed.
4. Workspace is reserved for skeletons and couplings, and freed heap is returned after assembly.

The 0055 results stand as published and are not merged with these. For reference only, since they ran separately: 0055 reported -22.3%
median wall, +3.5% median peak and `foil` +23.9% peak. The time gain is smaller here; I did not time the two
candidates side by side, so I cannot say how much of that is the repairs.

## Problems in my own work

- **Harness bug.** Pairs 2 and 3 of the seven cases first ran with garbled arguments and never reached the solver. The eight failed rows
  are in `results/harness-failures.jsonl`. I fixed the script and ran those pairs later, after the other sets. Pair 1 stands.
- **Early claim.** I reported 13 passing failure-mode tests when the plan was frozen, but had last run them before the final near-block
  change. They were rerun on the frozen file after the timing and pass.
- **Weak checks.** My first circles, two reciprocity cases and two power-balance shapes were below about 1,000 unknowns and never used the
  far operator. The table above counts only runs that did. A `foil` reciprocity run was refused in both versions because my script
  meshed it too coarsely.
- **Correction to 0055.** That report says stock's validation can miss one of the two dielectric equations. That is true of the
  *calibration* rows, which set the reference norm. The later validation rows are random, one per leaf, and normally cover both.

## Recommendation

1. **Do not integrate this revision.** It fails two published limits, gives no 2x gain and does not change systems below Automatic's
   10,000-unknown threshold.
2. **Do not retire it yet.** It was the more accurate version on 9 of 11 large cases and removes stock's misses there.
3. If work continues, share one basis between TE and TM when they are assembled separately. That is the likely remedy
   for `strips`, not yet tried. It needs a new freeze and new shapes. If a case is still over 5% slower after that, retire it.
4. Separately, stock's calibration rows should cover both equations. On `disc` stock took 5 times the
   wall time and 3.4 times the memory of the revision because of it. It belongs to the owner of the shared path.

## Exact sources

| Item | Identity |
|---|---|
| Stock | `9031e3af37857db4cd78c330b57722d0f03885a4` |
| `prototype/nested.py` | sha256 `03af3da6bf5ed9ee3506def8766887f1cb7ae2ac7a5f53758ad146d57b42803d` |
| `prototype/hmatrix.patch` | sha256 `64fa7f2c42a67db6e895f7a1e1dec73b1b3e325d0e41131b9d9a7f9dd685789d` |
| Patched `hmatrix.py` | sha256 `9f4d98c1e3b8df5f9ef6113644a9598f2aaa55c0295d9c0685161ce2f74103ba` |
| Plan, before timing | commit `acf1f58d569193dc2f08708c4573781440665404` |

The prototype has not changed since that commit. `research/g2d-0055/scripts/setup.sh` shows how to build both trees; the source has CRLF line
endings, which must be stripped before the patch applies. Host: 4-core Linux cloud VM, 16 GB. Nothing here was run on Windows.
This work is on my assigned evidence branch, in its own folder; I had no permission to push a separate one. No product file, default,
threshold, PR or earlier evidence was changed.
