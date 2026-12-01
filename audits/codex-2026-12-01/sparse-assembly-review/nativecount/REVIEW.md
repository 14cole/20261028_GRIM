# Requested panel support and actual interaction work

Claude's Cartesian panel-support counter is a reproducible **geometry-side request metric**. The compiled quadrature measures a different quantity. On the two-shell test, moving to nested skeletons raised the request proxy by 74%, the number of actual evaluations dispatched by 47%, and the number of distinct oriented wavenumber/panel/panel triples by only 2%. On the mixed conductor/coating/junction at 12 GHz, actual visits increased by 36% **while distinct wavenumber/pair triples fell by 4.8%**. The evidence supports increased quadrature work on both fixtures, and repeated visits explain much of it. Distinct physical coverage and actual repetitions must be reported separately.

## Fresh complete jobs

| Geometry and builder | Requested support pairs | Actual pair visits with repetitions | Distinct (k, observer, source) | Far Gauss-node pairs evaluated | Calls to native far library |
|---|---:|---:|---:|---:|---:|
| Coated shells, 10 GHz, shipping | 7,567,542 | 7,053,172 | 5,829,312 | 225,995,173 | 1,013 |
| Coated shells, nested | 13,193,653 | 10,393,346 | 5,944,944 | 309,499,523 | 918 |
| Mixed, 12 GHz, shipping | 18,310,697 | 14,201,867 | 11,907,297 | 424,315,420 | 2,590 |
| Mixed, nested | 26,432,892 | 19,331,187 | 11,340,599 | 552,548,420 | 1,848 |

The shells fixtures used 2,784 physical panels and 4,416 unknowns across three wavenumbers. The mixed geometry used 5,049 panels and 7,014 unknowns across four wavenumbers. All four returned both fields and passed the shipping gate. All request-side support totals matched Claude's original. Compared against the same variant on the archived four-thread jobs, both channels were bit-identical on both shells jobs and the mixed shipping job; on mixed nested the maximum discrepancy was 1.36e−14 of peak. The native far library handled every geometrically far integration in these runs. The two builders have exactly the same primary/extra near visits on each fixture (33,330 / 2,253 on shells, 51,217 / 2,958 on mixed). Their nonzero work difference arose entirely from the construction's far lists. No tile in these particular runs took the geometric-mirroring or far-distance attenuation-omission branch. [Score tables and phase/wavenumber breakdowns](summary.json)

The mixed candidate requested 4.0% fewer coefficient entries and used 29% fewer native far calls. Those calls integrated more active panel pairs per call. Accordingly, a counter for coefficients or library-call frequency alone would suggest progress in the wrong direction. In the mixed case the visits per distinct wavenumber/pair increased from 1.19 to 1.70. A global union of physical locations alone would also miss this cost. The C-ABI observations cover 10 and 12 GHz on these two fixtures. We did not re-instrument the 24 GHz or plain-conductor jobs.

## How the measurements were made

I ran the original fixed-P1 Compressed jobs at main `394f782` with Claude's selected nested constants and the original shipping builder, 180 monostatic angles and both polarizations. Each instrumented job ran in a fresh process pinned to one CPU and one BLAS thread. I kept the original source and libraries. The Python observer reads the actual mask pointer received by the shipped `ghost_far_block` C ABI after the call returns success. Independently, the higher-level wrapper records the resolved global panel indices under its mask, ensuring that its cardinality matches the C mask in every phase and wavenumber. The raw data keep per-phase, per-wavenumber, order, call counts and field files. Wall time and memory from this observer include overhead and are unsuitable as performance benchmarks. [Instrumented driver](measure.py)

The C source skips masked-out pairs and calls its kernel once per pair of Gauss nodes on each active panel pair. I compiled a temporary copy of the shipping source with counters directly inside those two loops. Thirty-six masked tiles comprising 1,667 active pairs, 46,988 kernel calls, panel basis widths 2/3/4 and quadrature orders 2/4/8 gave exactly the predicted counts. Every returned complex accumulator matched the release library bit-for-bit. This independent check includes all-zero masks and holes in masks. No compiled binary is required in the audit. [Native loop test](check_c.py)

An **actual visit** in this report is one accepted native far-mask pair at a particular wavenumber, one pair entering the near integrator at that wavenumber, or the additional opposing-normal near evaluation when a required reverse is absent. S and K computed together count as one visit; the quadrature-point tally is separate and covers the native far phase only. A “near” list of the hierarchical **matrix** commonly contains panels sent to the **geometrically far** native integrator. The two classifications describe different scales.

For unique coverage I retain a boolean matrix of the actually visited ordered panel indices per wavenumber and assembly. Repeated requests at the same ordered physical pair and wavenumber count once, also when the additional D operator is obtained there. A reciprocal calculation performed using the same kernel is one evaluation. The three counts answer different questions about how much surface was covered, how often it was evaluated, and how much quadrature that evaluation required.

## Sample-request counterexample on the original mixed drawing

At 12 GHz a shipping query for 2 rows by 878 columns has geometric support for 3,100 pairs and incurs only 148 actual visits, or 4.8% of that count. A different query for 110 rows by 549 columns has support for 19,432 pairs and incurs 31,080 actual visits, or 160% of the proxy. Both come from the same far-list phase of the same operator. This illustrates directly that the geometric product cannot give either an upper or a lower bound on actual visits. See the per-fetch raw arrays and the scoring script.

## Why the counts differ

Claude's `nested._counted` multiplies the distinct row and column panel supports using coordinates rounded to ten decimal places. It runs on the outer H-matrix coefficient fetch. Coating boundaries can share a physical coordinate or a geometry node while carrying different region/field unknowns. Production splits oversized coefficient queries, chooses active region routes and wavenumbers, shares eligible channels across TE and TM, and applies geometric, reciprocal and attenuation masks before numerical integration. Effective visits can therefore lie on either side of the request count. The native job data include any mirrored far visits, the union of route masks, and whether a C tile fell back to a full NumPy evaluation. These runs had no NumPy far fallback and no failed C call. The study counts repeated geometry/kernel evaluations within a fresh solve. There is no assumption of a persistent matrix or cross-job cache.

## Reproduction

Set `GRIM_ROOT` to an export of main at 394f782 and `SPARSE_STUDY` to Claude's `audits/claude-2026-12-01/sparse-assembly` directory at d633b9e, retaining its older sibling study sources. Set `PYTHON` to the Linux release Python and `BENCH_CPU` to an allowed CPU. The direct C validation requires a C99 compiler. From this directory run:

```sh
OPENBLAS_NUM_THREADS=1 "$PYTHON" check_c.py
bash run.sh
"$PYTHON" score.py "$SPARSE_STUDY"
```

The literal mixed-body input is included as `mixed12.geo`, and the original two-shell input is in Claude's pinned study's `inputs/two_shells.geo`. Running the scorer on archived results needs only Python with NumPy and Claude's saved fields. Fresh solves require the release libraries. The raw per-angle fields are compared with the corresponding archived four-thread solutions, each normalized by its reference peak per polarization. The Linux host was shared. This experiment does not cover Windows or a physical 32 GB desktop.
