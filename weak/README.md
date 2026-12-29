# Item 2. How deep is 3 dB accuracy?

**No common depth follows from certification.** A PEC disk can have a nearly exact weak VV return imposed by symmetry and a much worse HH return at a shallower cancellation. The default comparison uses the **whole pattern** with a 0.03 peak offset in its dB metric, and gates phase only when both levels exceed the floor. See `runs/quality.py:578–597` and `bor/dispatch.py:3136–3157` below `tools/GHOST/ghost_backend`. A mesh pass has the documented meaning. The risk arises when a user reads it as an absolute dB guarantee.

## Reproducible miss

From this directory in the requested virtual environment with `grim/tools/GHOST` on PYTHONPATH, run `python quick.py`. A 175.3 mm radius ideal conducting disk at 1 GHz, an open TYPE 1 sheet with exactly zero impedance, passes default certification on the ordinary 0 to 180 degree grid with 0.5 degree steps. At 56 degrees in HH the reported −60.74332 dBsm should be −57.49925 dBsm. That is **−3.24407 dB at 58.77480 dB below peak**, just 0.03589% of peak in absolute field magnitude. Three independent spectral resolutions give −57.499366, −57.499269 and −57.499250 dBsm. The mesh reports 0.02172% maximum complex change. Repeating with inches and the additional local angles gives the same answer within 0.000001 dB. With 40 elements per wavelength the error falls to −0.80986 dB. High confidence in a limitation of the certificate, no inference of a sign or coefficient bug.

Separately from random sampling, three independent HH roots were located in aspect and electrical radius, then radii rounded to 0.1 mm. See `NULLS.md`, `find_zeros.py`, `nulls.py` and `nulls.jsonl`. These are intentionally difficult cases, not frequencies of occurrence. The strongest default miss is at 123.3 mm and 39.62 degrees. There the answer is −60.8144 instead of −88.4511 dBsm, +27.6367 dB at a depth of 85.3732 dB with magnitude error 0.12438% of peak. Its error repeats in inches and drops to +10.9547 dB at 40 elements per wavelength. The next table gives the shallowest retained miss on each sampled cut, measured below the reference peak. Each cut also includes the ordinary half-degree samples from 0 through 90 degrees.

| Radius, mm | Default miss depth, dB | N = −6 miss depth, dB | Proposed default warning depth, dB |
|---:|---:|---:|---:|
| 123.3 | 54.02 | 44.34 | 33.39 |
| 175.3 | 58.02 | 49.87 | 54.05 |
| 227.9 | 61.11 | 55.58 | 50.29 |

The default 175.3 mm miss at 56.01 degrees is just 3.00034 dB. The ordinary-grid reproduction at 56 degrees has comfortable margin. Higher-resolution reference checks use the same 3 dB rule. A smallest observed miss is not a uniform bound at any intervening level.

## Random sample

The initial checkpoint contains the first 32 of 200 preregistered cases, all certified. Of 23,104 angle-channel samples, 22,133 passed the independent reference agreement rules. We omitted 14 exact physical nulls and 957 other unresolved angles, largely from the coarser polygon reference. See `report.txt`, `channels.csv` and `error.png`. Largest retained absolute errors were 0.22520 dB on 14 disks and 0.00475 dB on 18 polygons. Only three retained 2D points were 50 dB or more below peak. Disk VV stays accurate close to its edge-on zero because excitation and projection each carry a cosine. The very deep samples there give little evidence about other types of cancellation. Injecting a coherent 0.5% peak error along the measured field below −30 dB created 876 failures.

Run `python run.py` to compute missing cases, or give case numbers as arguments. Files under `out/` hold VV and HH arrays with columns in ascending half degrees. The two complex independent references are lo and hi. The certified field magnitude in the same normalization is ghost. The per-channel estimated maximum complex error relative to the larger comparison peak is estimate. The change column is ancillary. The first three pilots included the policy limit in their change extraction, which was then corrected. Their estimates were unaffected and only the estimates are used. Reanalyze with `python analyze.py > report.txt`. The CPU load varied and these are not timings.

## Reference checks and proposal

See [derivation](DERIVATION.md) and run `python reference.py`. A circle at ka = 3.7 independently checks the two layer equations against Fourier separation. Maximum relative magnitude error over both channels falls from 0.00002760 through 0.000003446 to 0.000000431 at 100, 200 and 400 nodes. The disk spectral method gives broadside amplitude divided by the exact Rayleigh leading term of 1.00535, 1.00133 and 1.00033 at ka = 0.1, 0.05 and 0.025. The largest complex difference between disk resolutions 9 and 13 at ka = 1, 5 and 10 is under 0.00000008 of peak. This angular-spectrum calculation shares no GHOST geometry, basis functions, integration or constants modules. We additionally enforce pointwise refinement checks because good peak-normalized convergence alone is inadequate.

Propose a per-frequency, per-channel **estimated 3 dB depth** of `20 log10((1 − 10^(−3/20))/e)`, where e is the existing estimated published complex maximum error normalized by the larger comparison peak. Use the same comparison peak for the level. In the random analysis we use the published peak as a proxy for the level, so the diagnostic can be slightly optimistic when the coarse peak is larger. If the absolute error were truly bounded by e times that comparison peak, a measured magnitude above that floor would have true magnitude between 0.708 and 1.293 times measured. The mesh estimate can be wrong. Flag an unavailable or zero estimate as unknown. Computing this takes one scalar operation per estimate and could start as an offline report. It warns for all three deliberate default misses. No change to defaults or file formats is assumed.

The observed depths are specific to these grids, corner angles, dimensions and PEC boundary conditions. We have not established coverage for arbitrary materials, CAD errors, frequency interpolation, differences of two fields or statistical independence of nearby angles.
