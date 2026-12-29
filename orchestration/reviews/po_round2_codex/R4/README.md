# PO SOLVER CROSS REVIEW 2 (Codex): R4

**Verdict.** On four smooth conducting spheres at four frequencies with the finer mesh, the GHOST option stayed within 3 dB on all 1,536 samples, while PO missed 864, including 576 within 10 dB of the reference peak.

## What the count means

Codex tested the two existing PO Solver settings in GRIM `c7edff98ee165cc1e925faa015015b7656e497e1` against an independent implementation of the analytic Mie series for a perfectly conducting sphere in free space. The sphere is the intended surface. The difference includes faceting and solver error. This is a canonical problem. It gives no error bound for arbitrary geometry or for a measured object.

For each radius and frequency the exact answer is identical for all 24 azimuths (0° through 345° by 15°), elevations 0° and 21°, and both co-polarizations. There are **16 distinct physical reference levels**. The 96 samples at each level test direction and polarization consistency. Treating them as independent trials would exaggerate confidence. Neither setting was tuned here.

| Mesh | Setting | VV over 3 dB | HH over 3 dB | Worst signed VV | Worst signed HH | Elapsed s | Peak MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 960 triangles | PO | 416/768 | 416/768 | +14.431 | +14.431 | 1.10 | 367 |
| 960 triangles | GHOST option | 0/768 | 0/768 | −1.328 | −1.345 | 76.05 | 1,904 |
| 3,968 triangles | PO | 432/768 | 432/768 | +14.473 | +14.473 | 1.87 | 1,444 |
| 3,968 triangles | GHOST option | 0/768 | 0/768 | −1.250 | −1.294 | 60.48 | 1,882 |

On the finer mesh the option brought 864 additional samples inside the tolerance. Absolute error increased in 52 samples, all still inside. Elapsed time increased by 58.60 s and the observed peak by about 438 MiB. These are four sequential solves per setting on a shared Linux guest with a four-CPU quota. Peak is the largest sum of process-tree resident memory sampled every 25 ms, including reused allocations and possibly counting shared pages more than once. Short peaks may escape sampling. These single timings do not establish scaling.

## Signed examples on the 3,968-triangle mesh

Differences are test minus Mie. Depth is the reference peak over the four frequencies for the same sphere minus the current reference. The exact angular depth at fixed frequency is zero.

| Radius mm | GHz | Az ° | El ° | Pol | Depth dB | Mie dBsm | PO dBsm | Δ PO dB | Option dBsm | Δ option dB |
| ---: | ---: | ---: | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 3 | 1 | 90 | 0 | HH | 39.436 | −84.008 | −69.534 | +14.473 | −85.302 | −1.294 |
| 8 | 5 | 0 | 21 | HH | 0.000 | −32.353 | −39.199 | −6.846 | −32.408 | −0.054 |
| 25 | 3 | 0 | 0 | VV | 2.790 | −28.665 | −25.607 | +3.057 | −28.610 | +0.055 |
| 100 | 10 | 90 | 21 | VV | 1.707 | −15.190 | −14.946 | +0.244 | −15.409 | −0.219 |

## Misses by depth and frequency

The finer-mesh counts below apply to VV and HH **each**. All finite samples count, including the 48 per polarization below −70 dBsm. All 48 of those missed with PO. No sampled depth exceeded 40 dB.

| Reference depth, lower bound included | PO over 3 dB | Option over 3 dB |
| --- | ---: | ---: |
| 0 to 10 dB | 288/576 | 0/576 |
| 10 to 20 dB | 0/48 | 0/48 |
| 20 to 30 dB | 96/96 | 0/96 |
| 30 to 40 dB | 48/48 | 0/48 |

At 1, 3, 5 and 10 GHz the PO miss counts were 144, 144, 48 and 96 out of 192 per polarization. The change is not monotonic. At 100 mm PO passed all four frequencies, while at 8 mm it missed all four. GRIM itself warned about small electrical size on all four sweeps. These misses alone do not identify an implementation fault.

## Levels and signed differences over azimuth

| Radius | Coarse | Fine |
| ---: | --- | --- |
| 3 mm | [960](sphere_3_960.png) | [3,968](sphere_3_3968.png) |
| 8 mm | [960](sphere_8_960.png) | [3,968](sphere_8_3968.png) |
| 25 mm | [960](sphere_25_960.png) | [3,968](sphere_25_3968.png) |
| 100 mm | [960](sphere_100_960.png) | [3,968](sphere_100_3968.png) |

The axes use local vertical scales. Where the polarizations coincide, the curves overlap.

## Reference and repeatability

The reference code is outside GRIM. Codex compared a 60-term SciPy evaluation with a 100-term, 60-decimal-digit evaluation using a Hankel recurrence and the Wronskian. The largest discrepancy at the 16 reference levels was 1.89 × 10⁻¹³ dB. A 10⁻⁹ dB numerical tolerance is conservative for this cross-check. The check covers numerical agreement for the ideal model. It cannot bound common modeling assumptions, physical radius or measurement errors.

`python orchestration/reviews/po_round2_codex/R4/spheres.py`

Use the pinned project dependencies. The script writes binary STL fixtures from 16 × 32 and 32 × 64 latitude and longitude divisions, calls the unchanged estimator, validates saved axes and regenerates the tables and plots. To score the committed levels without solving, run `python orchestration/reviews/po_round2_codex/R4/score.py`.

[All looks](looks.csv) · [Grouped counts](counts.csv) · [Numerical reference checks](reference.csv) · [Times, memory and warnings](costs.json) · [Original levels](raw.csv)
