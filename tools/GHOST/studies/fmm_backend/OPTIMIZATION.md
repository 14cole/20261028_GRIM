# Getting more out of the FMM

A second round of the [FMM study](README.md): what makes it faster, more accurate or leaner, and what does not. Research only. Nothing outside this folder has changed, and nothing here is submitted for `main`.

## Answer

**Yes, a lot more.** The FMM is now 3.3 to 5.8 times faster than Compressed at about 20,000 unknowns and needs 21–54% less memory, on all three bodies tried. The first round left the coated airfoil without any memory gain; that is fixed.

- It also beats Dense from about 4,000 unknowns, and ties with it at 2,300.
- **Two findings help today's backends as well.** Quadratic elements at 5 panels per wavelength give about the accuracy of linear ones at 20, with half the unknowns. And sharp corners are graded too shallowly.
- **It is a candidate, not a finished backend.** What is missing is listed [below](#what-is-still-open).

361 angles, both polarizations, 4 threads. Memory is the peak added by the whole solve. Single runs, one at a time on an otherwise idle machine with 16 GiB. *Too large* means Dense does not fit there.

| Body | Unknowns | Dense | Compressed | Before | Now |
|---|---|---|---|---|---|
| Metal, 3 GHz | 2,322 | 6.5 s, 307 MiB | 9.2 s, 189 MiB | 8.3 s, 235 MiB | **6.3 s, 148 MiB** |
| Coated airfoil, 1.5 GHz | 4,604 | 15.9 s, 1,073 MiB | 25.1 s, **346 MiB** | 21.8 s, 364 MiB | **13.1 s**, 397 MiB |
| Dielectric, 4 GHz | 5,912 | 24.7 s, 1,173 MiB | 27.4 s, 553 MiB | 21.2 s, 459 MiB | **11.5 s, 416 MiB** |
| Metal, 10 GHz | 6,580 | 37.5 s, 2,117 MiB | 39.7 s, 581 MiB | 21.6 s, 454 MiB | **14.8 s, 453 MiB** |
| Open cavity, 12 GHz | 7,490 | 50.6 s, 2,714 MiB | 44.2 s, 770 MiB | 26.9 s, 633 MiB | **16.4 s, 530 MiB** |
| Metal, 32 GHz | 20,316 | too large | 258.9 s, 3,062 MiB | 84.5 s, 1,783 MiB | **47.9 s, 1,418 MiB** |
| Dielectric, 16 GHz | 21,488 | too large | 210.6 s, 3,115 MiB | 86.1 s, 1,881 MiB | **36.5 s, 1,622 MiB** |
| Coated airfoil, 8 GHz | 22,794 | too large | 160.5 s, 1,976 MiB | 86.4 s, 2,032 MiB | **49.1 s, 1,561 MiB** |
| Metal, 64 GHz | 40,202 | too large | not run | not run | **129.7 s, 3,622 MiB** |

*Before* is the best version from the first round (`compact`). *Now* is the new `direct` profile, with its self-check on.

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

## Higher-order elements

These use GHOST's existing quadratic (P2) and cubic (P3) elements, so they would help Dense and Compressed as well. Errors are against a much finer cubic mesh, as a share of the peak field. The dB column is the worst single angle, nulls included.

| Body | Elements, per wavelength | Unknowns | Largest error | Worst angle |
|---|---|---|---|---|
| Metal, 10 GHz | P1, 20 | 6,580 | 9e-5 | 0.004 dB |
| | P2, 5 | 3,836 | 7e-5 | 0.003 dB |
| | P3, 4 | 5,028 | 2e-6 | 0.0001 dB |
| Dielectric, 5 GHz | P1, 20 | 7,320 | 3e-5 | 0.0006 dB |
| | P2, 5 | 4,744 | 1e-5 | 0.0005 dB |
| | P3, 4 | 6,096 | 8e-7 | below 0.0001 dB |
| Open cavity, 10 GHz | P1, 20 | 6,246 | 7e-4 | 0.10 dB |
| | P2, 7 | 4,404 | 3e-4 | 0.09 dB |
| | P3, 4 | 3,810 | 8e-5 | 0.08 dB |
| Coated airfoil, 3 GHz | P1, 20 | 8,666 | 6e-6 | 0.0005 dB |
| | P2, 5 | 5,006 | 6e-6 | 0.0010 dB |
| | P3, 4 | 6,154 | 5e-6 | 0.0008 dB |

- **P2 at 5 panels per wavelength matches P1 at 20 with 35–42% fewer unknowns** on the three bodies where I ran it. On the cavity it took P2 at 7, with 29% fewer.
- **P3 at 4 is 40–60 times more accurate than P1 at 20 on the smooth bodies**, with fewer unknowns.
- **Sharp corners take most of that gain away**, on the cavity and the airfoil. The next section shows why.

### Whole solves at full size

361 angles, both polarizations.

| Body | Elements, per wavelength | Unknowns | Compressed | FMM `direct` |
|---|---|---|---|---|
| Metal, 32 GHz | P1, 20 | 20,316 | 258.9 s, 3,062 MiB | 47.9 s, 1,418 MiB |
| | P2, 5 | 10,780 | 105.3 s, 1,675 MiB | **33.2 s, 1,151 MiB** |
| | P3, 4 | 13,164 | 142.7 s, 1,904 MiB | 39.6 s, 1,285 MiB |
| Dielectric, 16 GHz | P1, 20 | 21,488 | 210.6 s, 3,115 MiB | 36.5 s, 1,622 MiB |
| | P2, 5 | 11,824 | 122.7 s, 1,649 MiB* | **35.7 s, 1,154 MiB** |
| | P3, 4 | 15,144 | 169.0 s, 2,346 MiB | 41.4 s, 1,425 MiB |
| Coated airfoil, 8 GHz | P1, 20 | 22,794 | 160.5 s, 1,976 MiB | 49.1 s, 1,561 MiB |
| | P2, 5 | 11,566 | 85.6 s, **1,103 MiB** | **31.8 s, 1,103 MiB** |
| | P3, 4 | 14,824 | 126.5 s, 1,240 MiB | 34.9 s, 1,334 MiB |

\* The first run took 232.5 s and 2,015 MiB, with 105 s spent on the inverse. I did not look into why.

- **P2 at 5 is the cheapest choice for both backends**, at about the accuracy of P1 at 20. It halves the unknowns.
- **Compressed gains more from it than the FMM does.** The size of the FMM's inverse follows the electrical size of the body, and hardly the number of unknowns. On the coated airfoil the FMM's memory advantage disappears with P2 and P3, and only its speed is left.
- **P3 at 4 costs 10–19% more than P2** in FMM time and 12–23% more memory, and is far more accurate on smooth bodies.
- **This needs no new code.** GHOST's window already offers the polynomial order and the panels per wavelength.

### Corner grading is the bottleneck

*GHOST has since changed its corner panels, following the [wider study](../corner_grading/README.md). The numbers in this file were measured before that, with panels that halve toward a corner.*

GHOST already shrinks the panels next to a sharp corner. How far is set by a rule that matches P1's own error (`_sharp_grading_levels` in `twod/geometry.py`), and P2 and P3 use the same depth. I multiplied that depth, in this study's process only:

| Body | Elements, per wavelength | Depth | Unknowns | Largest error | Worst angle |
|---|---|---|---|---|---|
| Open cavity, 10 GHz | P1, 20 | as today | 6,246 | 7e-4 | 0.101 dB |
| | | twice | 6,270 | 6e-4 | 0.037 dB |
| | P2, 7 | as today | 4,404 | 3e-4 | 0.095 dB |
| | | twice | 4,452 | 2e-4 | 0.012 dB |
| | P3, 4 | as today | 3,810 | 8e-5 | 0.081 dB |
| | | twice | 3,882 | 4e-5 | 0.012 dB |
| | | three times | 3,954 | 3e-5 | 0.0015 dB |
| Coated airfoil, 3 GHz | P1, 20 | as today | 8,666 | 6e-6 | 0.0005 dB |
| | | twice | 8,724 | 9e-7 | 0.0002 dB |
| | P3, 4 | as today | 6,154 | 5e-6 | 0.0008 dB |
| | | three times | 6,406 | 1e-6 | 0.0006 dB |

**For about 4% more unknowns at most, the worst angle on the cavity improves 3 to 50 times.** Those angles are nulls: measured against the peak, the cavity's error improves only 1.1 to 3 times. On the airfoil that error improves 5 to 9 times. The effect does not depend on the FMM. It was tried on two bodies only here. **A wider study followed: [corner grading](../corner_grading/README.md).** It found a better way than more depth: smaller corner panels, a fifth of their neighbour instead of a half, at the same number of unknowns.

The reference meshes for those two bodies have deeper grading themselves, which could favour it. So I repeated the cavity with Dense and a second reference: P3 at 16 with today's grading, 15,006 unknowns. The result holds. The worst angle still improves from 0.088 to 0.035 dB for P1, and from 0.069 to 0.011 dB for P3. The two references differ from each other by 0.012 dB, so nothing smaller can be judged with the second one.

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
- **The check against GHOST's rows had to be loosened for P2 and P3.** They are compared with GHOST's own coefficients, whose 4e-11 error is above the study's limit. That limit is now 50 times wider for P2 and P3 only. A check against a finer rule would be better.
- **Fields.** Up to 7,490 unknowns, `direct` agrees with Dense to 2e-13 of the peak on the metal, dielectric and cavity bodies. On the coated airfoil the difference is 2e-11, for every FMM version and for Compressed alike, so it most likely comes from the Dense reference (see the [hand-off](handoff/HANDOFF.md), section 2.5). At about 20,000 unknowns it agrees with Compressed to 8e-12 for P1 and 1e-11 for P2 and P3. There it also agrees with the first round's version, which used GHOST's own near-field coefficients, to 4e-14 on the coated airfoil.
- **Low frequency.** The metal body solved down to 1 MHz, and the dielectric body and the cavity down to 10 MHz, with field errors of 1e-12 or less against Dense. The coated airfoil solved at 100 MHz and was refused at 10 MHz with a clear error. Its smallest boxes are then too small in wavelengths for the translations.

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

- **A single wrong near coefficient is still not caught.** I damaged the new version on purpose in 294 whole solves ([`faults-direct.jsonl`](faults-direct.jsonl)). All 90 faults introduced after the operator was built were stopped. Of 180 other construction faults, 165 were stopped and the rest moved the fields by 3e-11 or less. But none of the 24 single wrong near coefficients was stopped, and 15 of them gave a wrong field. The first round had the same gap. It matters more now, because these coefficients come from new code instead of GHOST's. The tests compare that code with GHOST on whole small matrices; the self-check only samples it.
- The direct inverse grows quickly with electrical size: 393 MiB per polarization on the metal body at 32 GHz and 1.2 GiB at 64 GHz. Higher-order elements do not shrink it much, because the physics sets it and not the mesh.
- GHOST's own steps and the self-check now take about a third of the solve. The comparison with GHOST's coefficients alone costs 5–8 s at 20,000 unknowns.
- The new code has not been reviewed, and has not run on Windows. There it is built without CPU-specific instructions, because of a known GCC fault with vectors on the stack. On Linux such a build needs 2 s more for the near field of the airfoil at 8 GHz, out of about 50 s in all.
- The earlier review's points still stand: unsupported formulations, forecasts and limits, shipped libraries, and the full validation suite.

## Found in production code

None of this is changed.

1. **Corner grading does not depend on the element order** (above). A small change with a large effect on worst-angle accuracy, for every backend.
2. **The junction integrals run one element at a time in Python** (`_segment_green`, called from `combined_regions.py`). On the airfoil at 8 GHz they take 2.7 s per polarization. A vectorised version in `quadrature.py` takes 0.07 s and agrees to 6e-15.
3. **P2 and P3 coefficients are accurate to about 4e-11**, against 1e-13 or better for most P1 ones. The fields here did not suffer, but it limits how strictly any backend can be checked.

## Recommendation

1. **`direct` is the candidate for `main`**, as the operator inside Compressed, above about 4,000 unknowns. It is the first version that is clearly better than Compressed in both time and memory on every large body tried with P1. It is not ready yet: it needs an independent review, a fallback for unsupported formulations, forecasts and limits, shipped libraries, a Windows run and the full validation suite.
2. **Better corner grading is the best small change**, and separate from the FMM. It helps every backend. The wider study with more corner angles, materials and impedances is done: see [corner grading](../corner_grading/README.md) for the change it recommends.
3. **P2 at 5 panels per wavelength is worth trying today**, without any code change. On the metal body it makes Compressed 2.5 times faster with 45% less memory. Sharp-edged bodies need a denser mesh until the grading is changed.
4. **For sweeps over many frequencies, run them side by side with one core each**, as far as memory allows.

## Files

| File | Contents |
|---|---|
| `quadrature.c`, `quadrature.py` | Near field and leaf maps |
| `farfield.py` | Translations in batches |
| `skeleton.c`, `skeleton.py` | The direct solver |
| `orders.py`, `orders.jsonl` | Element order and corner grading |
| `frequencies.py`, `frequencies.jsonl` | Frequencies in turn or side by side |
| `faults-direct.jsonl` | What the self-check did with damaged operators, from `faults.py` |
| `results.jsonl` | The solves above, in sections `direct` and `order` of `run_study.py` |
