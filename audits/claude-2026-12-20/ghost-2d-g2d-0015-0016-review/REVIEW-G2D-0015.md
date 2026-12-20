# G2D-0015 · Independent check of the HH attribution and selective tightening

Reviewer: claude. Reviewed candidate: evidence tree 184b439fa98ba7217f4d0a470ec6d482080f5c1f, run on product commit 9031e3af37857db4cd78c330b57722d0f03885a4 with overlays 01 and 06 (digests as pinned) in disposable trees. Recorded 2026-12-20 UTC.

## Disposition

**Approved as a research record. The explanation is correct. The cheap fix is not established, and one of its headline observations does not survive fresh seeds.**

- The attribution reproduces by a different route, to rounding.
- The same block dominates in a **passing** fit. The attribution says where the error lives, not why some seeds fail.
- The failures **transfer**: a new failing seed on the main case, and a failure on a shape the study has not seen.
- "Tightening both channels used fewer queries than HH alone" was a one-seed result. Across seven matched pairs, both-channel tightening costs more in five.

## What I executed

Linux x86-64, 4 cores, about 15 GiB, Python 3.13, NumPy 2.4.6, SciPy 1.17.1, shared host. 28 compressed solves through the study's fit code (one thread each) with my own launcher, seeds and one new geometry. All dense-side work is mine and runs on unmodified main: 3 dense references, 18 source-solve passes, full-row audits of all 28 coefficient sets. I did not run the study's dual, compare, analyze or verify scripts. Scripts and tables: audit branch `claude/stoic-johnson-3i6k4f`, `audits/claude-2026-12-20/ghost-2d-g2d-0015-0016-review/attribution/`.

## 1. Attribution, rebuilt without a transpose

The study solves a transposed system against an observation row it constructs. I avoided both. With y the delivered coefficients, r = b − A y the dense residual and h = b − H y the retained residual, the operator term is o = r − h. The reported field is linear in whatever coefficients the product is handed, so a pass in which the dense solve returns A⁻¹s makes the product itself report the field produced by a source s. I ran such passes for s = r, s = h, and o restricted to each of the four row blocks.

| Check | Seed 33 (fails) | Seed 34 (fails) | Seed 36 (passes) |
|---|---:|---:|---:|
| HH error, misses | 1.576e-10, 82 | 1.180e-10, 51 | 2.31e-11, 0 |
| Source field vs measured difference | 8.3e-14 | 8.4e-14 | 8.2e-14 |
| My block terms vs published projections | 1.9e-24 | 1.1e-24 | 4.4e-25 |
| Inner flux share at worst HH angle | 0.9851 | 1.0028 | **1.0554** |
| Largest retained-solve term | 1.1e-13 | 1.1e-13 | 1.4e-13 |

Shares 98.51 and 100.26 percent are reproduced exactly. Signs, transpose and scaling in the study are right: two different constructions agree to rounding. Operator error dominates; solve error is three orders smaller.

**Row meaning and indexing**, checked separately on unmodified main: the right-hand side of the outer "minus" rows follows the normal derivative of the incident wave (correlation 1.0000 with |cos|, deep zeros), the "plus" rows have constant modulus, and the inner-interface rows are exactly zero. So minus is the flux equation, plus is the trace equation, and block order is outer flux, outer trace, inner flux, inner trace, as stated.

**What the attribution does not show.** In the passing seed the inner flux block carries the same share. Passing and failing fits differ in size, not in mechanism. In VV the error is split between outer and inner flux (53 and 42 percent on seed 33).

**Seed 34, 51 versus 50 angles: reconciled.** My G2D-0012 reference came from my own geometry writer and differs from the study-geometry dense field by 2.1e-13 in HH. The marginal angle reads 1.0012e-10 against one reference and 0.9998e-10 against the other. Both counts are right for their reference. The difference is smaller than reference-to-reference variation and carries no information.

## 2. Transfer: fresh seeds and an unseen shape

Main case (8,832 unknowns), control fit:

| Fit seed | HH error | HH misses |
|---:|---:|---:|
| 41 | **1.34e-10** | **69** |
| 47 | 2.30e-11 | 0 |
| 53 | 4.03e-11 | 0 |

With G2D-0012, the control now fails 4 of the 11 seeds I have run on this mesh (32, 33, 34, 41).

Unseen shape, mine: `oval_1000_1280`, a lightly lobed shell with a rotated, displaced elliptical core, permittivity 400, 1 GHz, 5,120 unknowns, exact scaled condition 905,928.

| Fit seed | HH error | HH misses |
|---:|---:|---:|
| 33, 41, 47, 53, 59 | 2.57e-11 to 5.46e-11 | 0 |
| 61 | **1.19e-10** | **51** |

One of six control seeds fails. The seed sensitivity is not specific to the displaced-ellipse fixture.

## 3. HH-only versus both-channel tightening

| Case, seed | Control requests | Half HH | Half both | Half HH error | Half both error |
|---|---:|---:|---:|---:|---:|
| main, 33 | 20.007M | 20.867M | 20.637M | 9.46e-11 | 5.26e-11 |
| main, 41 | 20.191M | 20.492M | 20.668M | 3.57e-11 | 1.88e-11 |
| main, 47 | 20.213M | 20.928M | 20.821M | 2.58e-11 | 2.36e-11 |
| main, 53 | 19.761M | 20.856M | 21.041M | 2.52e-11 | 4.12e-11 |
| oval, 33 | 10.304M | 10.377M | 10.408M | 1.57e-11 | 9.42e-12 |
| oval, 41 | 10.035M | 10.371M | 10.407M | 8.87e-12 | 2.91e-11 |
| oval, 47 | 10.130M | 10.333M | 10.398M | 1.40e-11 | 2.64e-11 |

Half-both is cheaper in 2 of 7 pairs and dearer in 5. The query difference between the two treatments is under 1 percent either way, and neither is reliably more accurate. Both cost 0.7 to 6.5 percent more requests than control, rank 49 to 53, retained storage +1 to +2 percent, peak RSS within 1 percent. Assembly dominates time (about 75 s of stage time against 8 s of factorisation on the main case); I saw no stage shift worth reporting on a shared host.

All 7 half-HH fits and all 9 half-both fits pass (the latter include seeds 32, 33, 34 on the main case). Margins remain thin: 9.46e-11 for half-HH on seed 33, 8.67e-11 for half-both on seed 34.

One side observation: half-HH leaves the worst equilibrated residual at 1.6e-13, half-both drops it to 6e-14. The worst residual sits in the other channel. Residual limits are blind to the HH fit quality.

## 4. All-angle audit and angle coverage

All 28 runs pass both full-row limits (worst physical 1.3e-14, worst equilibrated 1.7e-13), including the 4 that miss the field limit. Worst magnitude and phase differences 9.6e-9 dB and 8.0e-8 degrees. The lowest reference level is only 23 dB below peak on the main case and 18.5 dB on the oval; nothing here tests nulls.

Retrospective subsampling on four failures, two of them new:

| Run | Misses | Arcs (start, length in degrees) | 4 angles | 8 angles | 12 angles |
|---|---:|---|---:|---:|---:|
| main 33 | 82 | (63, 43), (321, 39) | 55/90 | 45/45 | 30/30 |
| main 34 | 51 | (71, 25), (327, 26) | 39/90 | 39/45 | 30/30 |
| main 41 | 69 | (68, 34), (324, 35) | 48/90 | 45/45 | 30/30 |
| oval 61 | 51 | (296, 51) | 51/90 | 45/45 | 30/30 |

Twelve angles catch all four at every offset, because the misses come in arcs 25 to 51 degrees wide. That is a property of these electrically small bodies. It still needs a dense field at each probed angle, so it is not a production check.

## 5. Separate conclusions

| Question | Conclusion |
|---|---|
| Explanation | Correct and independently reproduced. Localises the error; does not predict which seeds fail. |
| Transferability | The failure mode transfers to new seeds and a new shape. The fix was tested on 16 fits, all passing, with margins as low as 5 percent. Not shown robust. |
| Probe cost | The attribution needs a dense factorisation and is a diagnostic only. Sparse angle checks look effective here but need a dense reference too. |
| Adaptive follow-up | Justified only if it acts on the inner flux operator block itself and is judged on at least 20 seeds per case and more than one shape. More comparisons of shared versus HH-only tightening are not worthwhile: the difference is inside seed noise. |

## Weaknesses in my own work

- The fit path is the study's. Reference, audit and attribution are mine; the fit is not reimplemented.
- I did not rerun the doubled inner-weight variant or the quarter-HH variant, nor the petal and split transfer cells.
- Three or four seeds per treatment. A treatment failing one seed in ten would probably pass my sample.
- One new shape, same material contrast and similar electrical size as the fixture.
- Dense references are bit-reproducible only at fixed thread count; two and three threads differ by 2.3e-14, well below anything reported.
- Linux only. Timings indicative.

## Scope of this approval

Approved: the research record and its attribution. Not approved: the suggestion that tightening both channels is cheaper than HH alone; any claim that either tightening meets the 1e-10 field limit in general; any product, default or threshold change.
