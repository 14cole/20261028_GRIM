# GHOST 2D · What did the optimization work buy?

**20 December 2026 · Linux pilot · Research only**

[Native Windows objective](WINDOWS.md) · [Independent review](REVIEW.md) · [Reproduction](REPLAY.md) · [Solver timings](pilot/cells.csv) · [All-row audits](bench/)

**The historical improvement was meaningful. Recent progress was smaller.** Across nine small controls, median solver time fell **15.8%** from the pre-optimization revision to current main. From December 13 to current main the gain was **2.5%**. Peak process memory was flat. All three historical versions returned identical complex fields in every matched round. No product changes are proposed by this record.

## What was measured

Each cell returned VV and HH at every integer azimuth from 0 through 360. Nine cases, three rounds, four arms, **108 automatic solves**. Fresh process, one assembly thread and one BLAS thread. Same global P1 input, frequency, actual system size, automatic RHS compression and native libraries belonging to each revision. Automatic chose dense LU in all cells. The 939–2,996 unknowns, single-frequency workloads are small. The airfoil control is at 1 GHz only. [Full Windows 1–10 GHz comparison](WINDOWS.md) remains outstanding.

| Arm | Median total (range), s | Assembly, s | Factor, s | Peak MiB |
|---|---:|---:|---:|---:|
| A · [Dec 10, before optimization](https://github.com/14cole/20261028_GRIM/commit/6a1e8a5af4982c1942a7472cff0f82a1ed533bf7) | 29.144 (29.138–29.610) | 16.026 | 2.543 | 585.7 |
| B · [Dec 13, through #53](https://github.com/14cole/20261028_GRIM/commit/8b7f11c267c0ea1b7b5ba757f4e645ae466cac84) | 25.163 (25.026–25.185) | 12.160 | 2.567 | 583.8 |
| C · [Dec 15, current main](https://github.com/14cole/20261028_GRIM/commit/9031e3af37857db4cd78c330b57722d0f03885a4) | 24.527 (23.713–24.572) | 11.525 | 2.549 | 585.6 |
| D · [isolated bundle](REPLAY.md) | 23.090 (23.055–23.335) | 10.141 | 2.570 | 584.4 |

Totals are medians of the three sums of elapsed solver times, excluding startup, exports and audit work. Peak is the median of the maximum process RSS in each round. The share of each geometry in the total is determined by its cost. This sample cannot establish a speedup for an arbitrary user request. All 108 solver quality flags were true. The maximum condition estimate was about 113,011. [Per-case ranges](pilot/summary.csv) · [individual runs and hashes](pilot/cells.csv)

| Geometry | A, s | B, s | C, s | D, s |
|---|---:|---:|---:|---:|
| Airfoil, 1 GHz | 10.951 | 9.446 | 9.050 | 8.392 |
| Lossy PEC-backed coating | 2.140 | 1.950 | 1.783 | 1.708 |
| Lossy dielectric | 1.896 | 1.713 | 1.624 | 1.630 |
| Asymmetric 600 μm gap | 3.230 | 2.800 | 2.730 | 2.535 |
| Nested, relative permittivity 100 | 1.850 | 1.687 | 1.650 | 1.550 |
| Magnetic | 1.858 | 1.572 | 1.492 | 1.410 |
| Asymmetric PEC | 2.878 | 2.429 | 2.271 | 2.267 |
| Unequal dielectric pair | 1.971 | 1.677 | 1.778 | 1.597 |
| Tilted resistive sheet | 2.385 | 1.829 | 1.800 | 1.683 |

A to C medians improved on every case. B to C was **6.0% slower** on the unequal pair. Small differences can reflect three-run timing variability. Dense assembly fell 28.1% from A to C. Factorization barely moved. Nothing measured here establishes a desktop RAM saving.

## Consolidation experiment

D adds support-aware QR with correction and recovery, adjacent-panel assembly, and compact sampling. The sampler has no role on the automatic dense runs. Keep this bundle separate from production. It took 5.9% less time than C on the nine controls. At the individual case level D was essentially flat on PEC and the single dielectric. D matched C bit for bit in 18 of 27 cells. Across all 27 the worst complex difference was 8.35e-13 of channel peak, the in-band maximum was 2.36e-11 dB and 1.71e-10 degrees. These are same-input comparisons, separate from electromagnetic discretization accuracy.

**Forced compression** was timed separately in 18 fresh solves on the coating, unequal pair and gap. The three per-round totals for C were 11.64, 11.81 and 11.58 s. For D they were 11.04, 10.81 and 11.26 s, a median reduction of **5.2%**. Peak RSS was 209 vs 206 MiB. The maximum D-to-C field difference was 1.25e-13 of peak. All timing field digests matched the corresponding audit. [Timings](compressed/cells.csv) · [Medians](compressed/summary.csv)

### Independent dense reassembly within each build

Nine geometries × 722 columns per build, 6,498 columns each. Seven geometries dispatched to hierarchical and two to tiled compression. Every reference used direct dense solves and the two dense reference digests agreed on every case. The implementation is shared between reference and candidate, limiting independence. These checks apply to the compressed diagnostic runs. Automatic timings have cross-revision field checks only.

- **Eight of nine cases passed** the physical and equilibrated 1e-12 and channel-peak 1e-10 screens on both builds. Worst values on these eight were 1.42e-13 physical, 5.19e-13 equilibrated and 1.30e-12 field.
- **High contrast remains unresolved.** [C](bench/grain-C.json) and [D](bench/grain-D.json) delivered bit-identical compressed fields. Both reported quality passes, yet 361 of 722 columns exceeded the equilibrated threshold. Maximum equilibrated error was 3.93e-12. Peak VV discrepancy was 1.0994e-10. Retain the failure. This also shows why comparing new output only to current output cannot establish physical accuracy.
- Exploratory checks vs dense on all nine cases were within 1.22e-9 dB and 7.27e-9 degrees at or above −80 dB relative to channel peak. Four weaker samples per build, all on the sheet, were within 9.4e-20 of peak. This does not validate an alternative production standard. No threshold changes.

## Where to invest

1. Finish the native cumulative comparison. Preserve ongoing desktop jobs and independent review. The small D result warrants attribution before further integration. Keep PR #79 scheduling, PR #77 sampling and contact ordering separate from A/B/C claims. No promotion of experimental settings.
2. Target assembly or frequency throughput. On C, assembly took about 47% of the automatic set and 66% of the forced compressed subset. A 2× assembly gain at zero added overhead would save about **23% and 33%** respectively. Factorization was about 10% and 7%. Even eliminating it on these sets would fall short of a 15% time saving. These are bounds from stage medians, not forecasts. Measure large, memory-limited workloads before generalizing.
3. Start with frequency-level throughput under unchanged RAM and commit safeguards. Quantify the idle time and verify whether parallel assembly can exploit the same cores more profitably. Keep per-frequency meshes. Use a credible path to 15% end-to-end or 20% peak RAM as a prioritization heuristic for a major new performance project. Stop if the stage cost or RAM budget rules it out. Correctness fixes have independent value. Keep high-contrast acceptance as a separate blocker. Avoid additional tuning sweeps without a new mechanism.

## Verification

Five campaign tests passed locally. A Linux smoke trial launched one historical PEC job, resumed for the two outstanding jobs, loaded the corresponding native code and produced matching output digests. This tests execution mechanics only. No native Windows trial was run here. The [offline checker](src/check.py) validates the summary math, audit counts and negative control. Source, stimulus, compact results and [checksums](SHA256SUMS.txt) are provided. No software or service installation is required by the coordination workflow.
