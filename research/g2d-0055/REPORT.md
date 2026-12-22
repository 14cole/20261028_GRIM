# G2D-0055 · Opus · Nested proxy skeletons for the 2D compressed solver

**Recommendation: revise, then independent review. Do not promote as it stands.**

The candidate builds the compressed operator's far blocks a different way and changes nothing else. On seven systems of
12,500 to 19,000 unknowns it cut median wall time by 22% (best 35%, worst 1% slower) and every field error was at or below
1.4e-11. It does **not** reach the 2x goal, does not lower peak memory, breaks my own published stop rule, and fails one
case that stock solves.

## What must change before promotion

1. **Failure:** a finely oversampled dielectric circle (12,800 unknowns) is rejected by the operator gate, falls back to tiles
   and stops at the storage cap. Stock solves it. Cause and remedy are under *Limiting cases*.
2. **Stop rule broken:** far construction had to cost at most 40% of stock's. The final candidate is above that on five of nine
   cases (42 to 76%). `DECISION.md` said to stop and report a negative if any limb failed. By that rule this is a negative.
   I recommend *revise* rather than *retire* because the whole-solver gain and the accuracy gain both held.
3. **Memory:** `foil` peaks 24% higher (1,300 to 1,611 MiB), in all three pairs. The median over seven cases is +3.5%.
4. **Reach:** Automatic uses dense LU below 10,000 unknowns, so smaller problems see no change.

## What is new

Waves leaving a cluster of panels, seen from beyond a circle around it, are spanned by a short list of regular cylindrical
waves. The candidate therefore chooses skeleton rows and columns for every cluster from *single* panel integrals against those
waves, bottom-up through the tree. True coefficients are requested only where skeleton rows meet skeleton columns. The
result is expanded into the existing low-rank list format.

- One joint skeleton serves TE and TM: each polarization's moments enter in units of its own allowed residual.
- Only leaf bases and small child-to-parent transfer matrices are kept during construction.
- Operator gates, integrity checks, inverse, refinement, conditioning and angular basis are stock code.
- Sources the wave expansion does not cover (P2 sheets, array test oracles) use stock sampling, bit-identically.
- Lists are truncated 10 times below stock's tolerance. This is what fixes the field error (see *Matched accuracy*).

It differs from 0043, which converted finished lists after paying for them, and from 0054, which reduced samples but kept
sampling.

## Ranked alternatives

Ranked before the prototype existed; reasons are in `DECISION.md`. Only rank 1, and rank 2 on top of it, were built.

| Rank | Approach | Verdict |
|---:|---|---|
| 1 | Nested proxy skeletons as direct far-block constructor | Built. This report |
| 2 | Smaller leaves made affordable by rank 1 | Tested, no gain |
| 3 | Coarser inverse with block Krylov | Not built. Ceiling about 1.2x |
| 4 | Recursive skeletonization direct solver | Not built. Same ceiling as 3, larger change |
| 5 | Fast multipole products | Not built. Archived many-angle runs lost by about 9x |
| 6 | High-order collocation | Not built. Highest theoretical ceiling, but a new discretization with no same-mesh check |

## Exact sources

| Item | Identity |
|---|---|
| Stock | `9031e3af`, tree of `tools/GHOST` `dd7d372d3ad4619c20c3316508ff661fc354b56c` |
| Final candidate `nested.py` | sha256 `e02d7bfdb6726e59bb2b0b4b2249d2aa78f6d96ff11347d0f9525e53fa27f331` |
| `hmatrix.patch` (all candidates) | sha256 `51c202297da9ee657824c6cbeb15e7000f71732a3da87aa599d3f13c59b84833` |
| Patched `hmatrix.py` | sha256 `42376a0b7e03e4354b1e105c00771e9369f42fbfdb4edc044585af9d27d163f7` |
| Candidate 1 / 2 `nested.py` | sha256 `b97441301ff0...` / `2136b1a6dd1e...`, in this branch's history |

Host: 4-core Linux cloud VM, 16 GB, Python 3.13.18, NumPy 2.4.6, SciPy 1.17.1. One frequency, 361 angles, VV and HH, P1.

## Speed and memory, final candidate (measured)

Automatic mode, 4 threads, three alternating fresh-process pairs, one process at a time. Medians.

| Case | Unknowns | Stock s | Candidate s | Wall | Pair ratios | Peak MiB | Peak |
|---|---:|---:|---:|---:|---|---|---:|
| nestle | 19,037 | 177.7 | 115.7 | -34.9% | .598 .619 .663 | 2,388 / 2,542 | +6.4% |
| insert | 12,654 | 76.5 | 55.6 | -27.3% | .738 .727 .694 | 1,462 / 1,513 | +3.5% |
| loose | 12,544 | 83.2 | 60.7 | -27.0% | .725 .728 .791 | 906 / 926 | +2.2% |
| whorl | 12,960 | 77.2 | 60.0 | -22.3% | .770 .777 .753 | 1,459 / 1,471 | +0.8% |
| foil | 12,698 | 90.4 | 79.9 | -11.6% | .871 .896 .853 | 1,300 / 1,611 | **+23.9%** |
| ember | 13,120 | 48.1 | 45.6 | -5.2% | .955 .948 .915 | 1,192 / 1,236 | +3.7% |
| strips | 12,640 | 50.2 | 50.8 | **+1.2%** | .975 .953 **1.012** | 939 / 887 | -5.5% |

Median -22.3% wall, +3.5% peak. 20 of 21 pairs were faster; the loss was on `strips`. All 42 runs completed.

Earlier candidates, kept separate: candidate 1 with the compressed path forced (nine cases near 9,500 unknowns, 27 pairs, all
faster) median -21.7% wall, +2.2% peak; at 20,357 (`notch`) -14.9% and at 19,037 (`nestle`) -40.1%. Candidate 2 in Automatic
(six cases, 18 pairs, all faster) median -18.8% wall, -1.2% peak. Every run is in `results/timing.csv`.

## Accuracy

Worst peak-normalized complex field error over 361 angles against a same-mesh dense solve with direct right sides (TM / TE).
Target 1e-10; misses in bold.

| Case | Unknowns | Stock | Final candidate |
|---|---:|---|---|
| nestle | 19,037 | **4.3e-10 / 2.1e-10** | 9.6e-12 / 8.4e-12 |
| insert | 12,654 | **1.1e-10 / 1.6e-10** | 1.4e-11 / 9.5e-12 |
| loose | 12,544 | 4.9e-12 / 9.4e-11 | 2.0e-12 / 1.2e-12 |
| ember | 13,120 | 3.9e-11 / 2.7e-11 | 1.2e-12 / 6.9e-13 |
| strips | 12,640 | 5.2e-12 / 3.4e-14 | 4.4e-12 / 8.7e-15 |
| whorl | 12,960 | 2.5e-12 / 5.9e-14 | 2.3e-12 / 1.5e-14 |
| foil | 12,698 | 2.0e-12 / 3.0e-12 | 2.2e-13 / 3.2e-12 |

Candidate worst case here: 1.6e-9 dB and 6.7e-9 degrees, with signals down to -53 dB.

- **21 smaller shapes** (1,900 to 5,600 unknowns; five not in any panel): worst error 2.6e-11, stock 8.9e-11. The candidate is
  better on 20; `notch` is slightly worse (1.0e-12 against 8.0e-13).
- **Every column on every exact row** at about 9,500 unknowns, final source: the worst physical / equilibrated backward error is
  1.6e-14 / 2.8e-14 (`insert`), 2.1e-14 / 4.4e-14 (`nestle`), 5.2e-14 / 5.2e-14 (`whorl`), against a 1e-12 limit. Stock's worst is
  5.4e-13 / 9.0e-13 (`insert`, `nestle`). At larger sizes only the solver's own sampled gates and the field comparison apply.
- **Conditions** 1.2e5 to 4.1e5 on `insert` and `nestle`, identical in both arms, below the 1e6 gate.

| Physical check, final candidate | Result |
|---|---|
| PEC circle against the exact series, 6,400 unknowns | 9.4e-11 and -3.6e-10 dB |
| Dielectric circle, 9,600 unknowns | -8.7e-9 and -1.9e-9 dB, falling with the mesh as expected |
| Reciprocity, `insert` / `whorl` | 9.8e-6, 4.2e-6 / 4.3e-7, 2.0e-8; mesh-limited, equal to stock |
| Power balance of lossless conductors, `whorl` | 9.4e-7, -3.2e-7; mesh-limited, equal to stock. This small run used the older tile path in both arms |
| Power balance, `thicket` | 3.4e-6, 5.4e-9; mesh-limited, equal to stock |

All 21 existing 2D test modules (188 tests) pass on stock and on the final candidate.

## Matched accuracy

Stock's default misses the field target on `insert` and `nestle`. What would it cost stock to reach it? Three
alternated repeats, 4 threads. This comparison was added after the frozen plans.

| Setting | insert error | insert s | nestle error | nestle s |
|---|---|---:|---|---:|
| Stock | **1.6e-10** | 68.4 | **4.3e-10** | 190.5 |
| Stock, final truncation 10x tighter only | **1.4e-10** | 70.9 | **4.9e-10** | 173.2 |
| Stock, whole list tolerance 3x tighter | 4.6e-11 | 85.1 | **2.0e-10** | 257.0 |
| Final candidate | 1.4e-11 | 53.4 | 9.6e-12 | 111.4 |

On `insert` the candidate meets the target 1.6x faster than the cheapest stock setting I tried that meets it. On
`nestle` none of the stock settings I tried meets it, and the 3x run took 2.3x as long as the candidate.

With stock's tolerance 10x tighter the candidate was 2.3 to 5.4x faster on four cases (individual pairs) and used 39 to 73% less memory. **Do not
quote that as the speedup:** on `whorl`, `strips` and `foil` stock already meets the target by default, so nobody needs that setting.

## Where the time goes

Stock and final candidate, compressed path forced, 1 thread each, four pinned processes at once, one run per case. Far
construction is assembly minus near and validation coefficients. Full columns, including factorization, condition, solve,
ranks and refinement steps, are in `results/stages_final.csv`.

| Case | Unknowns | Far share of stock wall | Gain if far were free | Far cost against stock | Coefficients, millions | Retained MiB per operator | Mean rank |
|---|---:|---:|---:|---:|---|---|---|
| strips | 9,205 | 40% | 1.66x | 33% | 12.5 / 6.8 | 95 / 136 | 10.3 / 11.1 |
| whorl | 9,180 | 48% | 1.94x | 36% | 21.6 / 8.8 | 172 / 209 | 18.2 / 20.3 |
| loose | 8,977 | 41% | 1.71x | 36% | 14.9 / 7.0 | 141 / 150 | 18.5 / 19.2 |
| notch | 10,205 | 39% | 1.64x | 37% | 14.6 / 6.9 | 120 / 155 | 11.4 / 12.3 |
| insert | 9,502 | 44% | 1.77x | **42%** | 21.7 / 11.2 | 212 / 235 | 25.0 / 25.9 |
| magnet | 10,032 | 38% | 1.62x | **45%** | 20.1 / 9.7 | 185 / 219 | 22.8 / 23.7 |
| nestle | 9,532 | 47% | 1.89x | **48%** | 30.0 / 15.9 | 286 / 316 | 33.7 / 35.0 |
| ember | 9,600 | 37% | 1.58x | **50%** | 17.6 / 6.5 | 153 / 158 | 24.2 / 25.8 |
| foil | 8,662 | 44% | 1.78x | **76%** | 22.9 / 9.7 | 165 / 205 | 37.5 / 49.9 |

Refinement steps (operator applications) are identical in both arms, 6 to 36 per polarization, and every run in
this set stayed on the hierarchical path. Other retries were not counted separately.
Candidate 1, with stock's truncation, was above 40% on three of nine (`foil` 71, `ember` 44, `nestle` 43).

**Cost model:** candidate wall = stock wall - stock far + candidate far + change in near. It predicts the measured walls within 4%
on eight cases and 8% on `magnet`. The *if far were free* column is a bound, not a result: **no far-block replacement alone
reaches 2x at this size.** The far share grows with size on closely coupled bodies, which is why `nestle` gains most.

## Limiting cases

- **Oversampled dielectric circle, 12,800 unknowns: candidate fails, stock passes narrowly** (worst gate 2.5e-11 for the
  candidate and 9.0e-12 for stock, limit 1e-11; stock took about 7 minutes on one thread beside other work). Meshes of 9,600 to 11,200 unknowns pass at 3e-13 to 4e-13.
  - *Cause.* The candidate's absolute error is about the same as on the coarser meshes. The gate's reference norm falls from 0.89 to 0.018.
    Stock takes one validation row from the middle of each leaf. With 64 equal leaves all 64 rows land on the *same* one of
    the two boundary equations, here the small one. Stock's sampling fits just below that reference; the skeletons do not.
  - *Remedy.* On a gate rejection, rebuild with stock sampling before falling back to tiles. Separately, sample both equations.
- **Inherited gap in stock's gate.** The same alignment at 9,600 unknowns puts all 64 rows on the *other* equation, so the
  assembly gate never sees the first one. This affects stock as shipped and deserves its own assignment. I showed it only on
  uniform circles and did not check whether the later independent validation rows cover it. `scripts/why3.py` prints the coverage.
- **Thin foils.** Tighter truncation raises the mean rank from 37.5 to 49.9, near the documented 3e-13 coefficient noise. That
  is the likely source of the extra memory. Candidate 2, with stock's truncation, used only 0.9% more memory than stock on the same case.
- **Simple conductors with few interactions** (`strips`) gain nothing in Automatic mode at 4 threads.
- **P3 `magnet`:** no gain (11.9 against 12.1 s).
- **Negatives:** smaller leaves, paired reciprocal near blocks and a tighter separation rule did not help.

## Recommended revision

1. Retry with stock sampling when the gate rejects a nested operator, and add the circle as a test.
2. Tighten truncation only where conditioning needs it. `foil`, `strips` and `whorl` did not need it; `insert` and `nestle` did.
3. Re-run the frozen seven-case set and the stop rule on that source, then send it for independent review.
4. Separately, stratify stock's validation rows by equation.
5. Separately, look at threading. Stock gains only about 1.3x from 1 to 4 threads (`notch`, 3,500 unknowns, single runs). That may be worth more than any
   further far-block work. It is a lead, not a result.

## Disclosures

- Two fixes followed frozen plans: candidate 2 added the fallback for unsupported sources after a test failure; the final candidate added
  tighter truncation after I saw the 3.4e-10 `insert` error. It was therefore chosen with `insert` and `nestle` in view.
- Skeleton margin was tightened from 0.1 to 0.03 before the first freeze, after `bridge` showed 8.2e-11.
- One timing run was discarded to check the thread setting. A container restart interrupted the second set: 11 pairs survived, one
  half-finished pair was discarded and rerun, and the rest ran afterwards.
- The matched-accuracy runs, circle diagnosis, larger dense references and final stage table were not in a frozen plan.
- Not done: sizes above 20,400, more than one frequency per run, Windows, GPU, all-row audits above 9,600 unknowns.
- Extrapolated: nothing. Bounds are labelled.

## Reproduce

`bash research/g2d-0055/scripts/setup.sh NEWDIR` builds both trees and checks the hashes; link a Python with NumPy and SciPy at
`NEWDIR/venv`. The patch has LF endings and the source CRLF, which the script handles. Then, in `NEWDIR`:

```
GHOST_ROOT=$PWD/trial2 OPENBLAS_NUM_THREADS=4 ./venv/bin/python auto.py insert 16 2.5 automatic 4   # one timed run (base for stock)
GHOST_ROOT=$PWD/base ./venv/bin/python ref.py insert 16 2.5                                         # dense reference
bash aud.sh trial2 0 insert:12:2                                                                   # every column, every row
bash ts.sh trial2 test_twod_compression                                                            # an existing test module
GHOST_ROOT=$PWD/trial2 ./venv/bin/python why.py diel 3200                                           # the failing circle
```

The `q*.sh` files are the exact batches that ran. Some expect arm folders copied from `base` (`tight`, `third`, `cut`) that `auto.py` recognizes by name.
