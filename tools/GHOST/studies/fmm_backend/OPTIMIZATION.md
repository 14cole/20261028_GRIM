# Getting more out of the FMM

A second round of the [FMM study](README.md): what makes it faster, more accurate or leaner, and what does not. Research only. It changes nothing outside this folder, and nothing here is submitted for `main`.

## Answer

**Yes, a lot more.** At about 20,000 unknowns the new `direct` version is 3.0 to 5.3 times faster than Compressed. It needs 55–56% less memory on the metal, dielectric and cavity bodies, and 22% less on the coated airfoil.

- It also beats Dense from about 4,000 unknowns, and roughly ties with it at 2,300.
- **It now checks every near-field coefficient, hands over what it cannot solve, and keeps to GHOST's memory limits** ([safeguards](#safeguards)). None of the 398 faults I planted gave a wrong field.
- **Quadratic elements at 5 panels per wavelength give about the accuracy of linear ones at 20, with half the unknowns.** With smaller corner panels that holds for sharp-edged bodies too. It helps today's backends as well.
- **It is a candidate, not a finished backend.** What is missing is listed [below](#what-is-still-open), above all an independent review.

361 angles, both polarizations, 4 threads. Memory is the peak added by the whole solve. Single runs, one at a time on an otherwise idle machine with 16 GiB. *Too large* means Dense does not fit there.

| Body | Unknowns | Dense | Compressed | Before | Now |
|---|---|---|---|---|---|
| Metal, 3 GHz | 2,322 | 5.8 s, 303 MiB | 7.7 s, 186 MiB | 8.3 s, 235 MiB | **5.3 s, 138 MiB** |
| Coated airfoil, 1.5 GHz | 4,604 | 13.7 s, 1,077 MiB | 20.3 s, 344 MiB | 21.8 s, 364 MiB | **12.6 s, 402 MiB** |
| Dielectric, 4 GHz | 5,912 | 22.7 s, 1,171 MiB | 24.6 s, 580 MiB | 21.2 s, 459 MiB | **10.6 s, 436 MiB** |
| Metal, 10 GHz | 6,580 | 28.7 s, 2,115 MiB | 31.7 s, 626 MiB | 21.6 s, 454 MiB | **13.1 s, 463 MiB** |
| Open cavity, 12 GHz | 7,490 | 43.2 s, 2,718 MiB | 36.8 s, 705 MiB | 26.9 s, 633 MiB | **16.8 s, 508 MiB** |
| Open cavity, 32 GHz | 19,925 | too large | 181.3 s, 2,541 MiB | not run | **42.4 s, 1,154 MiB** |
| Metal, 32 GHz | 20,316 | too large | 226.8 s, 2,996 MiB | 84.5 s, 1,783 MiB | **49.0 s, 1,315 MiB** |
| Dielectric, 16 GHz | 21,488 | too large | 215.5 s, 3,174 MiB | 86.1 s, 1,881 MiB | **41.0 s, 1,407 MiB** |
| Coated airfoil, 8 GHz | 22,794 | too large | 143.7 s, 1,957 MiB | 86.4 s, 2,032 MiB | **47.6 s, 1,523 MiB** |
| Metal, 64 GHz | 40,202 | too large | not run | not run | **141.3 s, 3,736 MiB** |

*Before* is the best version from the first round (`compact`), measured in an earlier session. *Now* is the `direct` profile with all of its checks on. The airfoil at 1.5 GHz was measured before the [corner panels were revised](#the-corner-panels-after-their-review), which left the number of unknowns as it was. At 8 GHz, Compressed and *Now* are the faster of two runs. The other runs were 18% and 13% slower.

The coated airfoil at 4,604 unknowns is the one case where `direct` needs more memory than Compressed.

## What made the difference

| Change | Effect |
|---|---|
| **Near field in C** (`quadrature.c`) | The coated airfoil's near blocks take about 3 s per solve instead of 18–30 s. They are also more accurate than GHOST's own (see [accuracy](#accuracy)) |
| **Far-field setup in batches** (`farfield.py`) | About 2 s per solve instead of 12 s on the airfoil. All leaf maps come from one C call and all translations of a level from one recurrence |
| **A direct solver as the inverse** (`skeleton.py`, `skeleton.c`) | Built in 5–8 s per polarization at 20,000 unknowns. One correction brings a solution to rounding level |
| **One polarization in memory at a time** | Now affordable, because the near field no longer dominates. This is what finally saves memory on the coated airfoil |
| **Freed memory returned after each tree level** | Building the inverse needs about 600 MiB at its peak on the metal body instead of 1,036 |
| **Error sizes and checksums in C** | 2 s less per solve |

### How the direct solver works

Seen from outside, a small cluster of unknowns behaves as if it had far fewer. The solver finds those few, eliminates the rest inside the cluster, and passes only the few to the next level up. It repeats this until one small dense system is left. This is recursive skeletonization (Martinsson and Rokhlin 2005; Ho and Greengard 2012).

It needs no new coefficients: near blocks, translations and expansions all come from the FMM.

The textbook elimination failed here. On the metal body its error stalled at 1e-6 however tight the tolerance, because some densities hardly radiate and also hardly act on their own cluster. Choosing which unknowns to eliminate by pivoting, as in Chandrasekaran, Gu and Pals (2006), fixed that. On the metal body with 2,322 unknowns, tolerances of 1e-6, 1e-10 and 1e-12 now leave errors of 8e-5, 7e-9 and 8e-11. The error grows with size: 1e-10 leaves 7e-8 at 20,316 unknowns. One correction against the FMM removes the rest.

## Safeguards

The first version of the study was [not cleared for use](README.md), mainly because an error in its operator could pass unnoticed. Its self-check closed most of that gap, but one wrong near-field coefficient could still slip through. `direct` now closes that too, and has the fallback and the limits that were missing.

### Every near coefficient is computed twice

The second evaluation uses more quadrature points, the two elements the other way round and a different table of the kernel, and it computes the junction integrals itself. Both must agree to 1e-11 of the coefficient's row and column. Sound operators stayed below 3e-13 on every shape tried: 292 cases with sharp, thin, coated and junction shapes. Before, 24 planted single errors all went unnoticed and 15 of them gave a wrong field.

I damaged the operator on purpose in 398 whole solves ([`faults-direct.jsonl`](faults-direct.jsonl)) and compared the fields with Dense:

| Fault | Solves | Caught | Not caught | Largest field error of those |
|---|---|---|---|---|
| One near coefficient | 24 | 21 | 3 | 5e-14 |
| A row or two columns of a near block | 30 | 30 | 0 | |
| A map, a translation or an index | 150 | 136 | 14 | 3e-11 |
| Changed after it was built, or during the solve | 90 | 90 | 0 | |
| A wrong constant that both evaluations use | 104 | 84 | 20 | 2e-13 |

**No fault gave a wrong field**, meaning an error over 1e-10 of the peak. The faults that were not caught are too small to matter, or change a rule that the mesh does not use.

The second evaluation takes 0.2 s of a 5 s solve and 2 to 4 s at about 20,000 unknowns, which is 3–9% of the whole.

### When the FMM cannot solve something, GHOST's own operator does

Compressed takes over for:

- resistive sheets, tapered or zoned impedances, and the other formulations that the study does not cover;
- an operator that fails its self-check, with a warning;
- a lack of memory while the operator is built. If Compressed would not fit either, its tiles take over;
- a computer without a C compiler, or with a damaged library.

Damage found later, while angles are being solved, stops the sweep with GHOST's own integrity error, as Compressed does. Automatic then solves again.

### Memory limits

GHOST decides before a solve whether it fits, how many angles to take at once and how much it may store. It now gets the FMM's own numbers for that. They come from the mesh and from a fit to finished inverses. In 14 solves from 2,322 to 40,202 unknowns the forecast was 1.05 to 1.35 times the real size of the operator, and 0.96 to 1.8 times that of the inverse. Six of them were not used for the fit; they lay between 1.07 and 1.5. The same cap is checked again while both are built.

This also turned up a leak in the study: the first polarization's matrices stayed in memory while the second was assembled. Fixing it lowered the peak of the dielectric body at 16 GHz from 1,743 to 1,480 MiB.

## Higher-order elements

These use GHOST's existing quadratic (P2) and cubic (P3) elements, so they help Dense and Compressed as well. Errors are against a much finer cubic mesh, as a share of the peak field. The dB column is the worst single angle, nulls included.

**P2 at 5 panels per wavelength now also works on sharp-edged bodies.** GHOST's new corner panels, each a fifth of its neighbour, made the difference. They are on this branch, and [submitted for `main`](#the-corner-panels-after-their-review).

| Body | Elements, per wavelength | Unknowns | Largest error, old → new corners | Worst angle, old → new corners |
|---|---|---|---|---|
| Open cavity, 10 GHz | P1, 20 | 6,246 | 6.8e-4 → 6.4e-4 | 0.101 → 0.041 dB |
| | **P2, 5** | **3,164** | 1.1e-3 → 1.0e-3 | 0.150 → 0.049 dB |
| | P2, 7 | 4,404 | 3e-4 → 2.1e-4 | 0.095 → 0.012 dB |
| | P3, 4 | 3,810 | 8.1e-5 → 3.3e-5 | 0.082 → 0.008 dB |
| Coated airfoil, 3 GHz | P1, 20 | 8,666 | 6.1e-6 → 5.8e-6 | 0.0005 → 0.0006 dB |
| | **P2, 5** | **5,006** | 6.2e-6 → 6.3e-6 | 0.0010 → 0.0008 dB |
| | P2, 7 | 6,502 | 5.6e-6 → 5.7e-6 | 0.0005 → 0.0005 dB |
| | P3, 4 | 6,154 | 4.7e-6 → 4.7e-6 | 0.0008 → 0.0007 dB |

- **On the cavity, P2 at 5 has the worst angle of P1 at 20 with half the unknowns.** Its largest error is 1.6 times higher. P2 at 7 is about three times better than P1 in both, with 29% fewer unknowns.
- **On the airfoil, P2 at 5 is as accurate as P1 at 20**, with 42% fewer unknowns. The new corner panels change nothing there. The end of the coating on the metal sets the error, and fixed meshes [still halve their panels](../corner_grading/README.md#where-a-layer-ends-on-metal) at such a place. With fifths there, P2 at 5 reached 2.2e-6 and P3 at 4 1.2e-6, but the condition number rose too far. The automatic mode has a middle way. Fixed meshes could get it too if the mesher knew the element order.
- **P3 at 4 is the most accurate choice here**: 20 times better than P1 on the cavity with 39% fewer unknowns, and slightly better on the airfoil with 29% fewer.
- The reference meshes are P3 at 12 with deeper corner panels. A second one, with the other ratio, agrees to 3e-7 on the cavity and to 8e-8 on the airfoil.

Smooth bodies have no corner panels, so nothing changed there:

| Body | Elements, per wavelength | Unknowns | Largest error | Worst angle |
|---|---|---|---|---|
| Metal, 10 GHz | P1, 20 | 6,580 | 9e-5 | 0.004 dB |
| | P2, 5 | 3,836 | 7e-5 | 0.003 dB |
| | P3, 4 | 5,028 | 2e-6 | 0.0001 dB |
| Dielectric, 5 GHz | P1, 20 | 7,320 | 3e-5 | 0.0006 dB |
| | P2, 5 | 4,744 | 1e-5 | 0.0005 dB |
| | P3, 4 | 6,096 | 8e-7 | below 0.0001 dB |

### Whole solves at full size

361 angles, both polarizations. Sharp-edged bodies, with the new corner panels:

| Body | Elements, per wavelength | Unknowns | Compressed | FMM `direct` |
|---|---|---|---|---|
| Open cavity, 32 GHz | P1, 20 | 19,925 | 181.3 s, 2,541 MiB | 42.4 s, 1,154 MiB |
|  | P2, 5 | 10,004 | 81.8 s, 1,273 MiB | 24.0 s, 879 MiB |
|  | P3, 4 | 12,021 | 94.1 s, 1,881 MiB | 29.9 s, 939 MiB |
| Coated airfoil, 8 GHz | P1, 20 | 22,794 | 143.7 s, 1,957 MiB | 47.6 s, 1,523 MiB |
|  | P2, 5 | 11,566 | 58.6 s, 1,045 MiB | 28.0 s, 948 MiB |
|  | P3, 4 | 14,824 | 86.0 s, 1,214 MiB | 31.8 s, 1,109 MiB |

Smooth bodies, measured before the second near-field evaluation was added, which now costs the FMM 1–2 s more:

| Body | Elements, per wavelength | Unknowns | Compressed | FMM `direct` |
|---|---|---|---|---|
| Metal, 32 GHz | P1, 20 | 20,316 | 258.9 s, 3,062 MiB | 47.9 s, 1,418 MiB |
| | P2, 5 | 10,780 | 105.3 s, 1,675 MiB | **33.2 s, 1,151 MiB** |
| | P3, 4 | 13,164 | 142.7 s, 1,904 MiB | 39.6 s, 1,285 MiB |
| Dielectric, 16 GHz | P1, 20 | 21,488 | 210.6 s, 3,115 MiB | 36.5 s, 1,622 MiB |
| | P2, 5 | 11,824 | 122.7 s, 1,649 MiB* | **35.7 s, 1,154 MiB** |
| | P3, 4 | 15,144 | 169.0 s, 2,346 MiB | 41.4 s, 1,425 MiB |

\* The first run took 232.5 s and 2,015 MiB, with 105 s spent on the inverse. I did not look into why.

The airfoil rows are the faster of two runs. The other runs were 9 to 18% slower, for both solvers alike.

- **P2 at 5 is the cheapest choice for both backends.** It halves the unknowns. Compressed gets 1.7 to 2.7 times faster with 45–50% less memory, the FMM up to 1.8 times faster with 19–38% less.
- **With P2, the FMM is 2.0 to 3.4 times faster than Compressed** on these four bodies, and uses 9–31% less memory. Its memory advantage is larger with P1, because the size of its inverse follows the electrical size of the body and hardly the number of unknowns.
- **P3 at 4 costs 7–25% more FMM time than P2** and 7–23% more memory. It is far more accurate on every body but the coated airfoil.
- **This needs no new code.** GHOST's window already offers the polynomial order and the panels per wavelength.

### The corner panels after their review

The first version of the new corner panels also used fifths where metal meets a coating. The smallest panel got so small there that GHOST's own Compressed refused the stock airfoil at 8 and 10 GHz with its usual linear elements. The [review of the change](https://github.com/14cole/20261028_GRIM/blob/claude/pensive-thompson-qgtjro/orchestration/reviews/UPD-032/README.md) found the same weakness on other bodies.

**The revision repairs this, and is [submitted for `main`](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8043736385).** [Corner grading](../corner_grading/README.md#where-a-layer-ends-on-metal) describes it. Condition numbers of the airfoil with P1 at 20; GHOST's limit is 1e6:

| Airfoil | Unknowns | Old corners | First version | Now |
|---|---|---|---|---|
| 8 GHz | 22,794 | 7.8e4 | 1.2e6, refused | 7.8e4 |
| 10 GHz | 28,466 | 9.3e4 | 1.7e6, refused | 9.3e4 |

**The FMM's own estimate is another number**, because it scales the matrix differently: 1.4e5 at 8 GHz now. It accepted the first version there, with 4.8e5. This is a point for the [review of the FMM](handoff/DIRECT.md).

## Sweeps over frequency

Four frequencies on the metal body, 9.7 to 10 GHz, about 6,500 unknowns, 361 angles, each in its own process:

| | One after another, 4 threads each | Side by side, 1 thread each |
|---|---|---|
| Compressed | 160.4 s, 600 MiB | 76.6 s, 1,730 MiB in total |
| FMM `direct` | 68.3 s, 455 MiB | **29.1 s**, 1,230 MiB in total |

**Running frequencies side by side is about twice as fast as giving each one more threads**, for both backends. Four threads make a single solve only 1.6–1.7 times faster. With enough frequencies in a sweep, one core each is the better use of the machine.

GHOST can already do this. The FMM's lower memory lets more of them run at once.

## Accuracy

- **Near-field coefficients.** Checked against a finer rule, the C quadrature is accurate to 5e-14 of a row's largest coefficient or better. GHOST's own is off by 1e-14 to 1e-13 in most P1 cases, by 2e-12 for the coated airfoil at 0.4 GHz, and by 2e-11 to 4e-11 for P2 and P3.
- **The comparison with GHOST's rows is looser for P2 and P3.** GHOST's own coefficients are off by up to 4e-11 there, so that limit is 50 times wider. The second evaluation, which does not use them, has the same strict limit for every order.
- **Fields, linear elements.** `direct` agrees with Dense to 2e-13 of the peak up to 7,490 unknowns. At about 20,000 unknowns it agrees with Compressed to 6e-12 or better.
- **Fields, P2 and P3.** The difference to Dense is up to 5e-12 on smooth bodies and the airfoil, and up to 5e-11 on the cavity. At 10,004 unknowns the cavity differs from Compressed by 1.6e-10. Dense and Compressed both use GHOST's coefficients, which are less accurate for these elements (above), so I expect most of it to come from there.
- **GHOST's compression of the angles can add more.** It lets a batch of angles share solutions. On the coated airfoil at 1.5 GHz the FMM's fields differ from Dense by 1.5e-10 with it and by 2e-14 without (see the [hand-off](handoff/HANDOFF.md), section 2.5).
- **Low frequency.** The metal body and the cavity solve down to 1 MHz, the dielectric body and the coated airfoil down to 10 MHz, with field errors of 5e-13 or less against Dense. Below that their smallest boxes are too small in wavelengths for the translations. The self-check notices, and Compressed takes over.

## Tried and not adopted

| Idea | Outcome |
|---|---|
| Smaller leaves (45 instead of 90) | 21% smaller operator but 34% more time on the airfoil, and no gain in peak memory |
| Larger leaves (180) | 15% less time, 40% more peak memory. Worth it only when memory is plentiful |
| 128 angles per block instead of 64 | Same time, 11% more memory |
| 32 angles per block | 4% less memory, 14% more time |
| Inverse in single precision | Would save about 190 MiB on the metal body, but each solution needs one or two more corrections. Not built; estimated by rounding the finished inverse |
| Looser inverse (1e-8 instead of 1e-10) | 22% smaller inverse and 12% less time on the airfoil, but the field error grows from 4e-14 to 4e-12 of the peak. A reasonable option, not the default |
| Sparse random sketches while building the inverse | Faster, but the inverse was almost 7,000 times less accurate on the airfoil |
| Stopping the elimination early with a larger dense system | Needs extra coupling blocks that cancel the saving |

Not tried: a graphics card, because this machine has none.

## What is still open

- **Nobody else has reviewed it.** The [review page](handoff/DIRECT.md) says what to test and where I would attack it.
- **It has not run on Windows.** There it is built without CPU-specific instructions, because of a known GCC fault with vectors on the stack. On Linux such a build needs 2 s more for the near field of the airfoil at 8 GHz, out of about 50 s in all.
- **Its libraries are built on first use.** GHOST would have to ship them like its own.
- **GHOST's full validation suite has not been run against it.** The study's own tests pass.
- **Resistive sheets, tapered and zoned impedances still go to Compressed.** They work, but gain nothing.
- **A lack of memory after assembly stops the solve.** The forecast is meant to prevent that.
- The direct inverse grows quickly with electrical size: 393 MiB per polarization on the metal body at 32 GHz and 1.2 GiB at 64 GHz. Higher-order elements do not shrink it much, because the physics sets it and not the mesh.
- GHOST's own steps and the self-check take about a third of the solve. The comparison with GHOST's coefficients alone costs 5–8 s at 20,000 unknowns.

## Found in production code

Only the first has led to a change.

1. **Corner panels shrank too slowly**, for every element order. The change is on this branch and submitted for `main`: see [corner grading](../corner_grading/README.md).
2. **The junction integrals run one element at a time in Python** (`_segment_green`, called from `combined_regions.py`). On the airfoil at 8 GHz they take 2.7 s per polarization. A vectorised version in `quadrature.py` takes 0.07 s and agrees to 6e-15.
3. **P2 and P3 coefficients are accurate to about 4e-11**, against 1e-13 or better for most P1 ones. The fields here did not suffer, but it limits how strictly any backend can be checked.
4. **On very small elements, the junction integrals lose digits.** GHOST never lets a distance fall below 1e-12 m. Where two elements of about 1.5e-6 m touch, that shifts one coefficient by up to 1e-7 (P1) or 1e-6 (P3) of the row's size. It is harmless: in the cases checked with Dense, the fields moved by 4e-13 of the peak at most.

## Recommendation

1. **`direct` is the candidate for `main`**, as the operator inside Compressed, above about 4,000 unknowns. With P1 it is clearly better than Compressed in both time and memory on every large body tried. Next comes an [independent review](handoff/DIRECT.md), then a Windows run, shipped libraries and the full validation suite.
2. **The new corner panels are submitted for `main`**, revised after a review. They help every backend.
3. **P2 at 5 panels per wavelength is worth trying today**, without any code change. It makes Compressed 1.7 to 2.7 times faster with about half the memory. On sharp-edged bodies it needs P2 at 7 until the corner panels are changed in `main`.
4. **For sweeps over many frequencies, run them side by side with one core each**, as far as memory allows.

## Files

| File | Contents |
|---|---|
| `quadrature.c`, `quadrature.py` | Near field and leaf maps |
| `farfield.py` | Translations in batches |
| `skeleton.c`, `skeleton.py` | The direct solver |
| `integrity.py`, `limits.py` | The self-check; fallback and memory limits |
| `orders.py`, `orders.jsonl` | Element order and corner grading |
| `frequencies.py`, `frequencies.jsonl` | Frequencies in turn or side by side |
| `faults-direct.jsonl` | What the self-check did with damaged operators, from `faults.py` |
| `results.jsonl` | The solves above, in sections `twice`, `corners`, `direct` and `order` of `run_study.py` |
