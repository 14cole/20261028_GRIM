# G2D-0044 independent review: vectorised far-integration kernel (corrected "safe" variant)

Reviewed evidence: cloud record at `4e0e0c1878f882a2e7ac09852234d6d060f51e10` (all files match `SHA256SUMS`); control main `9031e3af`. The G2D-0041 near-panel patch is not combined here. The accuracy note in the same tree (G2D-0045) is held separately and is not reviewed here.

Supporting files: https://github.com/14cole/20261028_GRIM/tree/f0814c243f002cd8e144cc93c20275050d3d195f/audits/claude-2026-12-20/ghost-2d-g2d-0044-review

Disposition: **approved as a research record.** The corrected kernel is bit-exact against the shipped library on every valid table I could construct, and it is faster in isolation. On complete solves of unseen shapes my host cannot distinguish its benefit from zero. It is not ready to ship.

Host: Linux x86-64, 4 cores, about 15 GiB, GCC 13.3.0 (cloud: 14.2), AVX-512F and DQ present (the CPU check required by the brief passes). My builds from the published `build.py` hash `fdcc6d19…` (safe), `cf0088dc…` (rejected draft), `5764b51c…` (unmodified source); the shipped library hash matches the record (`10f6f02d…`). Everything below except section 1 was directly executed by me.

## 1. Published table recomputes

From the raw `fixed0–3.gz` records with my own script (`scripts/rescore.py`): all 11 rows match `timing.csv` to the last digit; small-family median −4.02%, leave-one-out −5.05% to −2.99%, sums 380.35 → 371.32 s and 353.72 → 329.73 s; all 66 records match their earlier digests.

## 2. Source reading

I compared `wide.inc`, `fold.inc`, `guard.inc` and the build edits with the shipped `pair_p1` and `strip` routines line by line. Distances, the interpolation variable, the Horner chain, the projection, the sign flip, the inner sum over source nodes and the outer sum over observer nodes are evaluated in the same order with the same operations; the three destination layouts (single layer, double layer, transposed) map to the same positions. Unused vector lanes repeat observer node 0, and the masked load does not read past the panel. The destination and the search hint are untouched when a pair is refused. I found no arithmetic difference by reading.

## 3. Randomised bit-for-bit test (my own harness, not the cloud's)

`scripts/fuzz.py` calls `ghost_far_block` directly in the shipped library and in each candidate with identical inputs: 5, 6, 7 and 8 nodes; seven wavenumbers from 0.4 to 180 including lossy ones; block sizes 1–23; random masks from empty to full; both normal conventions; with and without the transposed output; accumulators prefilled with zeros, ordinary, tiny and huge values; panels that are short, mixed, long, vanishingly small, beyond the table, straddling an interval boundary, or sitting exactly on a boundary and its two neighbouring floating-point values; raised and rescaled first bounds; injected NaN, infinity and 1e200 coordinates. Outputs and status codes are compared byte for byte (NaN positions compared as positions).

| Candidate | Blocks | Panel pairs | Pairs taken by the new path | Mismatches |
|---|---|---|---|---|
| Corrected kernel | 100,000 | 7,133,081 | 1,898,243 | **0** |
| My rebuild of unmodified source | 100,000 | same | 0 | 0 |
| Rejected draft | 100,000 | same | — | **198**, all with a raised first bound, some changing a refusal into a success |

The harness therefore detects the defect the cloud reported in its draft, and finds none in the corrected kernel. A separate 5,000 properly truncated tables: 0 mismatches.

**One limit of the correction.** The fix tests only the first table bound. On tables whose bounds are out of order elsewhere the corrected kernel still differs from the shipped library: last bound lowered below an interior bound, 663 of 5,000 blocks differ; two interior bounds swapped, 2 of 5,000 (`scripts/fuzz_bad.py`). The reason is the same as for the draft: the new path checks only the interval it lands in, while the shipped path also checks the table's first and last bound for every distance. Product tables are strictly increasing by construction, so this is not reachable today, but "identical for any table" is not true and the precondition (strictly increasing bounds) should be stated, or both outer bounds checked.

## 4. Isolated kernel timing

132 × 139 blocks called through ctypes, alternating order, nine repeats (`scripts/micro.py`, `scripts/micro2.py`, `results/micro_summary.txt`). All 400 timed configurations returned identical outputs.

| Reference | Nodes | Active blocks | Blocks with under 80% of pairs accepted | Inactive (long spans) |
|---|---|---|---|---|
| Unmodified source, same compiler | 5 | −5.6% (−18.8 to +1.1) | −1.2% (−5.6 to +1.1) | −0.3% |
| Unmodified source, same compiler | 7 | −26.5% (−48.4 to −15.2) | −19.9% | −0.2% |
| Same, electrically distant panels | 5 / 7 | −10.3% / −29.4% | — | — |
| Shipped binary | 5 / 7 | −8.8% / −31.6% | −2.7% / −23.3% | −0.9% / −5.1% |

Two points. (a) The gain is real at kernel level, and larger for seven nodes than for five, as the cloud reported. (b) Against the shipped binary, blocks that never use the new path are still up to 5% faster. That is the compiler, not the kernel: my rebuild of the unmodified source is faster than the shipped binary. The cloud's complete-solve comparison (shipped binary against a fresh build) carries the same confound and should be repeated against a same-compiler rebuild of the unmodified source before any percentage is attributed to the kernel.

## 5. Complete solves on unseen shapes

Shapes from my G2D-0041 review plus two coarse variants of the same closed body made for this review (`scripts/big.py`): one at 55 GHz where 97% of pairs are attempted but only 71% accepted, one at 80 GHz where 18% are attempted. One thread, one process at a time, alternating fresh processes. Share of quadrature work taken by the new path, from the counting build: 93.1%, 92.0%, 73.2%, 92.2%, 68.8%, 12.8%.

| Case | Unknowns | Route | Work on new path | Pairs | Solver change (range) | Assembly | Factorization (untouched control) | Faster |
|---|---|---|---|---|---|---|---|---|
| star6k | 5,966 | dense | 93% | 3 | −0.73% (−5.4, +2.5) | −10.5% | −7.5% | 2/3 |
| star10k | 10,126 | hierarchical | 92% | 3 | −2.93% (−3.7, −1.3) | −4.9% | +4.9% | 3/3 |
| mix9k (sheet, closed, coated) | 8,593 | dense | 73% | 3 | −3.02% (−4.2, +4.9) | −3.5% | −5.9% | 2/3 |
| skew12k dielectric | 12,000 | hierarchical | 92% | 3 | −2.79% (−23.2, +0.9) | −3.4% | −7.9% | 2/3 |
| mixed-span variant | 5,951 | dense | 69% | 9 | +0.09% (−11.6, +20.9) | −0.9% | +0.1% | 4/9 |
| long-span variant | 5,949 | dense | 13% | 7 | +2.08% (−4.1, +8.7) | +2.5% | +0.6% | 2/7 |

Total over the first three rounds 1,082.3 → 1,069.9 s (−1.15%). Peak memory unchanged (within 0.4%). All 56 timed runs passed the built-in checks with one field digest per case. Captured solution vectors on three cases (10,126 and 12,000 hierarchical, mixed-span dense) are bit-identical between builds in all 12 batches.

Reading:

- The factorization stage, which this change cannot touch, moved by −8% to +5% between arms in three-pair medians and by up to 17% in single pairs. My noise floor is therefore larger than every solver effect in the table. None of these rows establishes a gain or a loss.
- After three pairs the mixed-span variant looked 5.6% slower with 0 of 3 wins. Six further pairs removed the effect (+0.09%, 4 of 9). Three pairs are not enough for effects of this size, here or in the cloud table.
- The long-span variant is the only row leaning slower (+2.1%, 2 of 7 faster, control +0.6%). It is within noise but is the direction to watch: when the block filter passes but few pairs are accepted, each refused pair pays for a vector distance evaluation that is then discarded.

## Weaknesses

- Noisy host: complete-solve conclusions are limited to "no effect larger than about 5% either way". I cannot confirm or refute the cloud's −4.0% and −5.8% medians.
- Complete solves compared the shipped binary with my rebuilt candidate, so they carry the compiler confound described in section 4; I did not run a same-compiler complete-solve control.
- One CPU model, one compiler. No AMD, no non-AVX-512 machine, no Windows, no macOS. The fallback on CPUs without AVX-512 was not exercised by me (the cloud's portable build was not rebuilt here).
- The randomised test covers first-order work at 5 and 7 nodes with pass-through at 6 and 8. Higher orders and direct flux go through the unchanged path and were exercised only through complete solves and the cloud's own checks.
- I did not rerun the cloud's 188 unit tests, its 48-point quadrature study or the cylinder series.
- Multi-threaded assembly was not tested; the routine keeps its state on the stack, and I saw nothing shared, but that is a reading, not a test.
- No case above 12,000 unknowns.
