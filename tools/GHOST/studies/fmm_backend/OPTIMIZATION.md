# Getting more out of the FMM

A second round of the [FMM study](README.md): what makes it faster, more accurate or leaner, and what does not. Research only. It changes nothing outside this folder, and nothing here is submitted for `main`.

## Answer

**Yes, a lot more.** At about 20,000 unknowns the new `direct` version is 3.0 to 5.3 times faster than Compressed. It needs 55–56% less memory on the metal, dielectric and cavity bodies, and 22% less on the coated airfoil.

- It also beats Dense from about 4,000 unknowns, and roughly ties with it at 2,300.
- **In [GHOST's default mode](#in-ghosts-default-mode) it matches or beats GHOST's own choice from about 5,000 unknowns on, with less memory in every case.** Above 14,000 unknowns it is 2.4 to 7.4 times faster.
- **It now checks every near-field coefficient, hands over what it cannot solve, and keeps to GHOST's memory limits** ([safeguards](#safeguards)). None of the 436 faults I planted gave a wrong field.
- **Quadratic elements at 5 panels per wavelength give about the accuracy of linear ones at 20, with half the unknowns.** With smaller corner panels that holds for sharp-edged bodies too. It helps today's backends as well.
- **It is a candidate, not a finished backend.** What is missing is listed [below](#what-is-still-open). An [independent review](https://github.com/14cole/20261028_GRIM/blob/0b186f90cefa57545412f1b3eb66b646df76d3c7/orchestration/reviews/FMM_direct/README.md) found no wrong field on 178 other bodies.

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

The coated airfoil at 4,604 unknowns was the one case where `direct` needed more memory than Compressed. A [leaner version](#what-made-this-possible) has since brought it below, and the others down as well.

## In GHOST's default mode

The measurements above request a backend and a fixed mesh. GHOST's window does neither by default. It solves the body on two meshes of long quadratic and cubic elements, refines them until they agree, and chooses the backend itself: **Dense below 10,000 unknowns if it fits, Compressed above.** The study could not run that way at first. Now it can, and Automatic takes the FMM from 5,000 unknowns when both fit.

361 angles, both polarizations, 4 threads, single runs one after the other. *Unknowns* are those of the largest mesh. *GHOST* is its own choice.

*Speed, memory* compares the FMM with GHOST's choice: 2× is twice as fast.

| Body | Unknowns | GHOST | FMM | Speed, memory |
|---|---|---|---|---|
| Metal, 10 GHz | 3,564 | Dense: 13.6 s, 832 MiB | 14.6 s, 284 MiB | 0.9×, 2.9× less |
| Coated airfoil, 3 GHz | 4,126 | Dense: 15.3 s, 926 MiB | 20.6 s, 335 MiB | 0.7×, 2.8× less |
| Metal, 12 GHz | 4,356 | Dense: 18.2 s, 1,169 MiB | 19.3 s, 347 MiB | 0.9×, 3.4× less |
| Metal, 16 GHz | 5,160 | Dense: 27.8 s, 1,562 MiB | **25.9 s, 447 MiB** | 1.1×, 3.5× less |
| Open cavity, 12 GHz | 5,658 | Dense: 31.8 s, 1,804 MiB | **30.2 s, 432 MiB** | 1.1×, 4.2× less |
| Coated airfoil, 5 GHz | 6,238 | Dense: 30.5 s, 1,876 MiB | **28.2 s, 458 MiB** | 1.1×, 4.1× less |
| Dielectric, 8 GHz | 6,360 | Dense: 35.1 s, 1,540 MiB | **28.0 s, 507 MiB** | 1.3×, 3.0× less |
| Coated airfoil, 8 GHz | 9,088 | Dense: 79.9 s, 3,654 MiB | **44.2 s, 714 MiB** | 1.8×, 5.1× less |
| Dielectric, 16 GHz | 10,620 | Compressed: 161.6 s, 1,757 MiB | **60.5 s, 1,068 MiB** | 2.7×, 1.6× less |
| Metal with a resistive sheet beside it, 20 GHz | 14,218 | Compressed: 199.7 s, 1,513 MiB | **65.0 s, 862 MiB** | 3.1×, 1.8× less |
| Open cavity, 32 GHz | 14,844 | Compressed: 237.9 s, 3,090 MiB | **83.2 s, 1,094 MiB** | 2.9×, 2.8× less |
| Metal, 32 GHz | 15,156 | Compressed: 247.5 s, 4,046 MiB | **102.5 s, 1,238 MiB** | 2.4×, 3.3× less |
| Dielectric with a resistive sheet on it, 20 GHz | 20,244 | Compressed: 274.9 s, 2,188 MiB | **57.5 s, 1,082 MiB** | 4.8×, 2.0× less |
| Metal, partly tapered impedance, 100 GHz | 24,068 | Compressed: 538.4 s, 3,767 MiB | **115.8 s, 1,414 MiB** | 4.6×, 2.7× less |
| Metal with a resistive sheet beside it, 40 GHz | 28,337 | Compressed: 939.8 s, 4,290 MiB | **126.3 s, 1,779 MiB** | 7.4×, 2.4× less |

- **From about 5,000 unknowns on, the FMM is at least as fast as GHOST's choice.** From about 9,000 it is 1.8 to 7.4 times faster.
- **It needs less memory in every case**, a fifth to a third of GHOST's below 10,000 unknowns and a third to two thirds above.
- **Below about 5,000 unknowns Dense is faster**, by 6 to 34%. The coated airfoil is the hardest case, because GHOST's own coefficients take longest there and the self-check compares with them.
- **Resistive sheets and tapered impedances are covered now.** They used to go to Compressed.
- **All runs were certified, and none was handed over.** The fields agree with GHOST's to 1e-10 of the peak or better, with one kind of exception here and [another](#found-in-production-code) that the review found on thin coated wings. On the metal body at 32 GHz and the open cavity they differ by 5e-8 and up to 3e-5. These bodies are symmetric, and rounding decides which side GHOST refines first (`Indicators.marked` in `twod/adaptivity.py`). GHOST's own fields differ from their mirror image by just as much. With the FMM's fields mirrored, the two agree to 5e-12 and 1.1e-10.

### What made this possible

| Change | Effect |
|---|---|
| **Translations share their transforms** | All translations of a tree level now use one forward and one backward FFT per cluster. A product takes 15–20% less time |
| **Products take 32 angles at a time** | They stay in the processor's cache, and the workspace shrinks from over 100 MiB to 25–75 |
| **One heap for all threads** (`limits.share_one_heap`) | Freed memory really goes back to the system. With glibc's default, over 100 MiB stayed behind. Same speed |
| **Housekeeping once per solve** | Thread limits and garbage collection took 1.3 s of a 15 s run, now 0.3 s |
| **A second medium per side** | Covers impedances that vary or jump, and sheets |

The sizes of [the first table](#answer), measured again with these changes. The coated airfoil at 1.5 GHz was the one case where `direct` needed more memory than Compressed.

| Body | Unknowns | Dense | Compressed | FMM `direct` | FMM before |
|---|---|---|---|---|---|
| Metal, 3 GHz | 2,322 | 5.9 s, 305 MiB | 8.9 s, 189 MiB | **4.6 s, 96 MiB** | 5.3 s, 138 MiB |
| Coated airfoil, 1.5 GHz | 4,604 | 15.6 s, 1,071 MiB | 23.8 s, 332 MiB | **12.3 s, 257 MiB** | 12.6 s, 402 MiB |
| Dielectric, 4 GHz | 5,912 | 24.8 s, 1,171 MiB | 26.9 s, 526 MiB | **10.0 s, 275 MiB** | 10.6 s, 436 MiB |
| Metal, 10 GHz | 6,580 | 32.9 s, 2,115 MiB | 32.8 s, 620 MiB | **13.4 s, 281 MiB** | 13.1 s, 463 MiB |
| Open cavity, 12 GHz | 7,490 | 43.3 s, 2,712 MiB | 37.9 s, 720 MiB | **14.9 s, 337 MiB** | 16.8 s, 508 MiB |
| Open cavity, 32 GHz | 19,925 | not repeated | not repeated | **43.0 s, 913 MiB** | 42.4 s, 1,154 MiB |
| Metal, 32 GHz | 20,316 | not repeated | not repeated | **48.2 s, 1,180 MiB** | 49.0 s, 1,315 MiB |
| Dielectric, 16 GHz | 21,488 | not repeated | not repeated | **44.3 s, 1,295 MiB** | 41.0 s, 1,407 MiB |
| Coated airfoil, 8 GHz | 22,794 | not repeated | not repeated | **58.2 s, 1,412 MiB** | 47.6 s, 1,523 MiB |
| Metal, 64 GHz | 40,202 | not repeated | not repeated | **147.2 s, 3,450 MiB** | 141.3 s, 3,736 MiB |

This saves 30 to 40% of the memory at the small sizes and 7 to 21% at the large ones. Differences in time below about 17% mean nothing here: Dense and Compressed did not change, and took up to that much longer this time. The airfoil at 8 GHz looks slower, but the old version took 60 s when I repeated it the same day, and the new one 58 s.

## GHOST's own validation suite

[`validate.py`](validate.py) runs GHOST's tests with the FMM in place of Compressed, and GHOST's comparisons with dense matrices. The results are in [`validation.jsonl`](validation.jsonl).

**Tests.** All 208 tests in 23 of the 27 test modules. Left out are the study's own, two for the Assembly tab and one for the window's job objects.

| Setting | Passed | Not passed | Systems solved by the FMM |
|---|---|---|---|
| GHOST as it is, the FMM in place of Compressed | 196 | 12 | 49 in 20 tests |
| The same, but Compressed and so the FMM is the default at any size | 194 | 14 | 79 in 27 tests |
| That setting without the FMM, to compare | 206 | 2 | none |

**No test of fields, limits or safeguards fails.** The 12 tests damage or replace parts of Compressed's own code (`HMatrixFactor`, `build_pair`) and wait for its reaction, which the FMM never triggers. The FMM needs its own versions of them; the study has those for its self-check, its fallback and its limits. The other two fail without the FMM as well.

**Comparisons with dense matrices.** GHOST's `benchmark_twod_asymmetric.py` solves with the full matrix, puts the FMM's solution into every one of its rows and compares the fields. All 29 comparisons pass: 15 shapes with linear elements, 7 of them also with quadratic and cubic ones, 1,571 to 13,417 unknowns. The fields differ by 4e-12 of the peak at most, against a limit of 1e-10. Nothing was handed over.

### What it found

The suite was worth running. It turned up three faults that my own shapes had not, all fixed now:

| Fault | Where it showed | Fix |
|---|---|---|
| **The inverse was wrong.** The study combines unknowns with random numbers from a table of 2^18. Neighbours with sizes such as 1,536 met the same numbers again, so a cluster seemed to need 605 unknowns instead of about 1,300. The solve stopped with an error; it did not give wrong fields | GHOST's `bridge60` with cubic elements, 13,417 unknowns | The table's length is now a prime number. The inverse then leaves 1e-11 of a right-hand side. It is also tried when it is built, and Compressed takes over if it does not work |
| **A sound operator was refused.** GHOST's own coefficients lose digits at joints with elements of a few nm | GHOST's `sheet40`: a resistive sheet that meets a dense dielectric body, with elements of 5 nm there | The comparison with them has a wider limit at joints |
| **GHOST's setting "auto" for the assembly threads stopped the FMM** | Tests that use that setting | The study asks GHOST for the number |

## On Windows

A [workflow](../../../../.github/workflows/ghost-2d-fmm-study-windows.yml) for this branch runs the study on GitHub's Windows machines. There the libraries are built without CPU-specific instructions, because of a known GCC fault with vectors on the stack.

- All of the study's tests pass. Two about shared temporary folders are skipped, because Windows gives each account its own.
- Five bodies in the default mode were certified without a hand-over, and their fields agree with GHOST's as on Linux.

| Body | Unknowns | GHOST | FMM |
|---|---|---|---|
| Metal, 10 GHz | 3,564 | Dense: 8.1 s, 745 MiB | 10.3 s, 304 MiB |
| Coated airfoil, 3 GHz | 4,126 | Dense: 8.2 s, 808 MiB | 12.6 s, 369 MiB |
| Open cavity, 12 GHz | 5,658 | Dense: 18.1 s, 1,725 MiB | 21.2 s, 454 MiB |
| Dielectric, 8 GHz | 6,360 | Dense: 21.0 s, 1,462 MiB | **17.2 s, 448 MiB** |
| Metal with a resistive sheet beside it, 40 GHz | 28,337 | Compressed: 519.3 s, 3,904 MiB | **144.5 s, 1,750 MiB** |

A second run landed on a machine half as fast, with the same ratios. The break-even is a little higher than on Linux, nearer 6,000 unknowns.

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

I damaged the operator on purpose in 436 whole solves ([`faults-direct.jsonl`](faults-direct.jsonl)) and compared the fields with Dense:

| Fault | Solves | Caught | Not caught | Largest field error of those |
|---|---|---|---|---|
| One near coefficient | 24 | 21 | 3 | 5e-14 |
| A row or two columns of a near block | 30 | 30 | 0 | |
| A map, a translation or an index | 166 | 149 | 17 | 5e-11 |
| Changed after it was built, or during the solve | 96 | 96 | 0 | |
| A wrong constant that both evaluations use | 120 | 100 | 20 | 2e-13 |

**No fault gave a wrong field**, meaning an error over 1e-10 of the peak. The faults that were not caught are too small to matter, or change a rule that the mesh does not use.

The second evaluation takes 0.2 s of a 5 s solve and 2 to 4 s at about 20,000 unknowns, which is 3–9% of the whole.

### When the FMM cannot solve something, GHOST's own operator does

Compressed takes over for:

- the formulations that the study does not cover, such as thin magnetic films;
- an operator that fails its self-check, with a warning;
- an inverse that does not work. It is tried once on a random right-hand side when it is built;
- a lack of memory while the operator or its inverse is built. If Compressed would not fit either, its tiles take over;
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
- **The comparison with GHOST's rows is looser for P2 and P3, and at joints and free ends.** GHOST's own coefficients are off by up to 4e-11 for these elements, and by 1.5e-10 at a joint with elements of 5 nm. That limit is 50 times wider there. The second evaluation, which does not use them, has the same strict limit everywhere.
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
| Solving 32 angles per block | 4% less memory, 14% more time. Only the products [now take 32 at a time](#what-made-this-possible) |
| Inverse in single precision | Would save about 190 MiB on the metal body, but each solution needs one or two more corrections. Not built; estimated by rounding the finished inverse |
| Looser inverse (1e-8 instead of 1e-10) | 22% smaller inverse and 12% less time on the airfoil, but the field error grows from 4e-14 to 4e-12 of the peak. A reasonable option, not the default |
| Sparse random sketches while building the inverse | Faster, but the inverse was almost 7,000 times less accurate on the airfoil |
| A second near-field pass in single precision | Not built. It would save time only in a step that takes 3–9% of the solve |
| Stopping the elimination early with a larger dense system | Needs extra coupling blocks that cancel the saving |

Not tried: a graphics card, because this machine has none.

## What is still open

- **The review came before the last changes.** It covers commits `ee910751` and `fd109791`. The leaner version and the fixes from [GHOST's own suite](#what-it-found) are newer. The [review page](handoff/DIRECT.md) lists what to test.
- **Its libraries are built on first use.** GHOST would have to ship them like its own.
- **On small coated bodies Dense is still faster** (see [the default mode](#in-ghosts-default-mode)). Most of the difference is GHOST's own evaluation of the coefficients that the self-check compares with.
- **Thin magnetic films still go to Compressed.** They work, but gain nothing.
- **On Linux it changes a setting of the whole process.** All threads share one heap of the C library from the first solve on.
- The direct inverse grows quickly with electrical size: 393 MiB per polarization on the metal body at 32 GHz and 1.2 GiB at 64 GHz. Higher-order elements do not shrink it much, because the physics sets it and not the mesh.
- GHOST's own steps and the self-check take about a third of the solve. The comparison with GHOST's coefficients alone costs 5–8 s at 20,000 unknowns.

## Found in production code

Only the first has led to a change.

1. **Corner panels shrank too slowly**, for every element order. The change is on this branch and submitted for `main`: see [corner grading](../corner_grading/README.md).
2. **The junction integrals run one element at a time in Python** (`_segment_green`, called from `combined_regions.py`). On the airfoil at 8 GHz they take 2.7 s per polarization. A vectorised version in `quadrature.py` takes 0.07 s and agrees to 6e-15.
3. **P2 and P3 coefficients are accurate to about 4e-11**, against 1e-13 or better for most P1 ones. It limits how strictly any backend can be checked, and it shows in the fields of thin coated bodies. The review measured a difference of 1.6e-8 of the peak on a coated wing of 1.8 m. On a wing of 0.18 m it is 1.8e-9. With twice the integration points GHOST's own code comes within 4e-11 of the FMM there ([`finer_rule.py`](handoff/scripts/finer_rule.py)), so the FMM's fields are the more accurate ones. The cause is the tolerance of 1e-9 at which GHOST accepts a pair of elements (`NEAR_PAIR_QUADRATURE_RTOL`). Both of its meshes share the error, so its comparison of the two cannot show it. At this size it is harmless.
4. **On very small elements, the junction integrals lose digits.** GHOST never lets a distance fall below 1e-12 m. Where two elements of about 1.5e-6 m touch, that shifts one coefficient by up to 1e-7 (P1) or 1e-6 (P3) of the row's size. It is harmless: in the cases checked with Dense, the fields moved by 4e-13 of the peak at most. On GHOST's own test shape `sheet40`, with elements of 5 nm at a joint, a calculation with 30 digits confirms it: the study's coefficients are right to 1e-15, GHOST's are off by up to 1.5e-10.
5. **Compressed could save about 65 MiB on Linux with one setting.** `MALLOC_ARENA_MAX=1` makes all threads share one heap. That is 15% of its memory on the coated airfoil at 1.5 GHz, at the same speed.
6. **Rounding decides which side of a symmetric body is refined.** `Indicators.marked` in `twod/adaptivity.py` sorts nearly equal scores as they come. The result can lose its symmetry, by 2e-5 of the peak on the open cavity at 32 GHz. Counting scores within a small tolerance as equal would prevent it.
7. **On tapered and zoned impedances two kinds of rows use different values.** The rows from the double layer take the mean at a node, those from the single layer the value of the element. The study copies this, so that both solve the same system. I have not measured what it does to the fields.

## Recommendation

1. **`direct` is the candidate for `main`**, as the operator inside Compressed, with Automatic preferring it to Dense from about 5,000 unknowns. In its current form it is better than Compressed in both time and memory on every body tried, on fixed meshes and in GHOST's default mode. An [independent review](https://github.com/14cole/20261028_GRIM/blob/0b186f90cefa57545412f1b3eb66b646df76d3c7/orchestration/reviews/FMM_direct/README.md) confirms this on other bodies. Next come shipped libraries, if the owner wants it in `main`.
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
| `results.jsonl` | The solves above, in sections `twice`, `corners`, `leaner`, `automatic`, `direct` and `order` of `run_study.py` |
| `validate.py`, `validation.jsonl` | GHOST's own tests and dense comparisons with the FMM in place of Compressed |
