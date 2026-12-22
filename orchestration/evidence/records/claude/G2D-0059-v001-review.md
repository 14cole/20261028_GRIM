# G2D-0059 · Independent review of streamed near-panel integration

**Disposition: approved as research.** The streamed routine is mathematically correct, agrees with a 30-digit reference to rounding, never changed a pass/fail outcome on 14 cases, and falls back to the stock routine bit for bit when it should. Its own speed gain is real but small: about 5–6% at 1,000–4,000 unknowns and an estimated 1–3% at 9,000–12,000. Most of the headline saving comes from the earlier endpoint method (G2D-0051), not from streaming. The extra field miss on the two-body case is not caused by either method: on my host the stock solver already has that miss. Production integration should stay on hold, as Cloud says.

Reviewed evidence: a6ece0b816c30f254a13c12d2dbaa6c0534aed82 (72 checksums pass; `score.py` rebuilds the published tables), frozen source 3a45f9cccbb0ef0af99306af374fac946299fb44 (`panels.c` and `panels.py` byte-identical to the evidence copy), endpoint method 70192d4c, solver main 9031e3af.

Supporting files: https://github.com/14cole/20261028_GRIM/tree/0abd5fb698bddf0ee49d687a8911e0467703bca5/audits/claude-2026-12-20/ghost-2d-g2d-0059-review

Arms: *stock*; *endpoint* (G2D-0051 only; Cloud's "radial"); *stream* (G2D-0059 only); *joint* (both).

Host: Linux x86-64, 4 cores, Python 3.13.18, NumPy 2.4.6, SciPy 1.17.1, GCC 13.3.0 (Cloud used GCC 14.2). I built the library with Cloud's flags. Everything below was executed here unless marked as read from Cloud's files.

## 1. The routine itself

I re-derived the series from the standard expansions of J0 and Y0. The coefficients, the derivative series and both normal-sign conventions in `panels.c` match the derivation and the stock code. With the guard |k|r ≤ 2 the first dropped term is at most 1/(13!)² ≈ 2.6e−20.

Own test (`scripts/kern59.py`), random separated panel pairs, seven wavenumbers (real; loss ratios 0.02, 0.5 and 3; |k| from 0.001 to 2.5), panel lengths 0.02, 0.2 and 0.6 in units of 1/|k|, both normal conventions:

| Check | Pairs | Worst relative difference (per 2×2 block) |
|---|---|---|
| Streamed vs stock, single layer | 2,520 | 1.5e−15 |
| Streamed vs stock, normal derivative | 2,520 | 1.0e−15 |
| Streamed vs 30-digit Hankel at the same nodes, single layer | 252 | 1.3e−15 |
| Streamed vs 30-digit, normal derivative | 252 | 1.1e−15 (5.7e−15 entry by entry) |
| Stock vs 30-digit (for comparison) | 252 | 9.2e−16, 1.1e−15 |

Guards. Each of these returned the stock result bit for bit: one pair in a batch moved out of range, Im k > 0, quadrature order 8, coincident panels, a NaN coordinate, a missing library, a second-order mesh. A point exactly at the range limit is accepted (difference 1.9e−16); the next floating-point value above it is rejected. Requesting only one layer returns that layer unchanged and zeros for the other.

## 2. Full solves with all-row dense audits

Forced compression, 361 angles, VV and HH, one thread. Reference: stock dense LU with direct angles on the same mesh. Every delivered column (722 per solve) is checked on every row against the stock dense matrix, original and equilibrated scale. New shapes, fixed before any run: two lossy bodies across a 2 mm gap (*gap2*, and *gap2big* at 10,164 unknowns), a permittivity-17 body (*dense17*), a conductor with three 1.5 mm fins and 40:1 neighbouring panel sizes (*fins*). The rest are my G2D-0051 shapes, never run with streaming before.

| Case | Unknowns | Condition | Regular pairs streamed / returned to stock | Field error vs dense: stock | joint | Field change from stream alone | from endpoint alone | Row misses, any arm | Field misses per arm |
|---|---|---|---|---|---|---|---|---|---|
| gap2 | 2,010 | 5.8e4 | 8,654 / 0 | 9.84e−12 | 9.82e−12 | 2.6e−14 | 1.6e−13 | 0 | 0 |
| dense17 | 1,836 | 2.4e4 | 8,454 / 0 | 4.94e−13 | 4.90e−13 | 2.1e−15 | 3.5e−14 | 0 | 0 |
| fins | 1,633 | 2.6e3 | 12,767 / 0 | 4.77e−13 | 4.77e−13 | 1.1e−15 | 2.6e−15 | 0 | 0 |
| mix (two dielectrics and a sheet) | 1,226 | 1.2e4 | 13,024 / 0 | 1.29e−12 | 1.29e−12 | 1.7e−15 | 4.4e−15 | 0 | 0 |
| backed2 (coated, impedance-backed) | 977 | 4.4e3 | 4,006 / 0 | 2.70e−14 | 5.64e−14 | 1.0e−14 | 5.1e−14 | 0 | 0 |
| jitter2k (lossy magnetic, 8:1 panels) | 4,000 | 3.3e4 | 21,258 / 0 | 1.82e−12 | 1.82e−12 | 2.2e−15 | 2.7e−15 | 0 | 0 |
| coarse (8.5 panels per wavelength) | 160 | 1.0e2 | 0 / 640 | 6.49e−14 | 6.37e−14 | 0 (bit-identical) | 3.9e−15 | 0 | 0 |
| coarsediel | 300 | 4.9e2 | 600 / 600 | 1.45e−13 | 1.44e−13 | 2.3e−15 | 6.4e−15 | 0 | 0 |
| saw2k (1,000 teeth) | 9,754 | 1.3e3 | 120,029 / 0 | 2.19e−12 | 2.19e−12 | 4.1e−15 | 7.9e−15 | 0 | 0 |
| skew2k (coated offset body) | 2,000 | 5.4e4 | 10,022 / 0 | 2.49e−12 | 2.45e−12 | 9.3e−15 | 8.0e−14 | 0 | 0 |
| star | 919 | 1.6e2 | 3,882 / 0 | 8.74e−15 | 8.69e−15 | 2.7e−15 | 3.2e−15 | 0 | 0 |
| mix9k | 8,593 | 1.4e5 | 65,139 / 0 | 3.22e−11 | 3.22e−11 | 3.3e−15 | 7.4e−15 | 0 | 0 |
| gap2big | 10,164 | 2.9e5 | 37,400 / 0 | 6.69e−11 | 6.67e−11 | 1.4e−13 | 6.2e−13 | 0 | 0 |
| pebbles (Cloud's adverse case) | 4,082 | 1.6e5 | 16,320 / 0 | 1.35e−10 | 1.36e−10 | 1.9e−13 | 1.6e−12 | 0 | 4 in every arm, stock included |

Worst all-row errors over all arms: 2.2e−13 physical, 5.1e−13 equilibrated. Maximum ranks were equal across arms in every case. Streaming moves the field 5 to 10 times less than the endpoint method does.

## 3. The two-body field miss is inherited

Cloud reported 3 misses for stock and 4 for joint at the default seed, the extra one at 241° HH. I rebuilt the same geometry from Cloud's coordinates. The condition estimate matches (1.56e5).

| Fit seed | Stock: max field error, misses | Endpoint | Stream | Joint |
|---|---|---|---|---|
| default | 1.348e−10, 4 | 1.359e−10, 4 | 1.349e−10, 4 | 1.358e−10, 4 |
| +3 | 8.65e−11, 0 | 8.76e−11, 0 | 8.65e−11, 0 | 8.75e−11, 0 |
| +4 | 9.31e−11, 0 | 9.41e−11, 0 | 9.31e−11, 0 | 9.40e−11, 0 |
| +5 | 9.52e−11, 0 | 9.62e−11, 0 | 9.52e−11, 0 | 9.61e−11, 0 |
| +6 | 1.231e−10, 13 | 1.233e−10, 13 | 1.231e−10, 13 | 1.233e−10, 13 |

At the default seed the stock solver on this host gives 1.00335e−10 at 241° HH, already over the limit; Cloud's host gave 9.935e−11. The crossing flips with the platform alone. Seed +6 is a new adverse seed: 13 misses (5 HH, 8 VV) in all four arms identically. Streaming shifts these fields by 2e−13 of peak and the endpoint method by 1.6e−12, against a seed-to-seed spread of about 5e−11. All row checks pass in every run (worst 1.9e−13 physical, 9.9e−14 equilibrated), so the row checks do not see this failure. This is a weakness of the compressed far interaction on this problem and belongs with the fit work (G2D-0057), not with this candidate.

My own two-body case (*gap2*) passed at the default seed and at four further fit seeds in all arms (worst 8.0e−12).

## 4. Controls

| Control | Result |
|---|---|
| Second-order mesh, stock vs joint | Field digest identical; 8,324 pairs correctly bypassed |
| Library unavailable | Field digest identical to stock |
| Four threads vs one, stream (gap2, fins) | Field digests identical |
| Repeat runs | All 393 timed runs passed the product gate and gave one field digest per case, arm and mode; the forced-compression digests equal the audited ones |
| Peak memory | Unchanged (−0.6% to +0.2% joint vs stock, except −1.7% on the smallest case) |

## 5. Speed

### Quiet repeat (one pinned core, nothing else running, four rotated quartets per case and mode)

Median change in solver wall time.

| Case | Mode | Stock, s | Endpoint alone | Stream alone | Stream added to endpoint | Joint |
|---|---|---|---|---|---|---|
| backed2 | forced | 3.0 | −11.2% | −6.1% | −5.8% | −17.5% |
| dense17 | forced | 6.3 | −11.6% | −7.7% | −5.2% | −17.8% |
| fins | forced | 7.4 | −7.9% | −3.6% | −6.0% | −13.4% |
| gap2 | forced | 7.6 | −16.5% | −5.7% | −3.6% | −19.3% |
| jitter2k | forced | 14.4 | −8.3% | −5.6% | −7.2% | −16.7% |
| mix | forced | 5.7 | −19.8% | −5.2% | −6.2% | −23.9% |
| backed2 | Automatic (dense) | 1.9 | −17.6% | −5.4% | −10.5% | −24.6% |
| dense17 | Automatic | 4.3 | −16.3% | −3.3% | −7.8% | −21.5% |
| fins | Automatic | 4.8 | −13.2% | −8.6% | −7.1% | −19.7% |
| gap2 | Automatic | 4.4 | −16.5% | −6.5% | −5.5% | −21.2% |
| jitter2k | Automatic | 15.6 | −10.5% | −2.7% | −4.4% | −11.7% |
| mix | Automatic | 2.8 | −17.2% | −4.4% | −6.1% | −22.0% |

Median over cases: joint −17.6% forced and −21.3% Automatic; stream added to endpoint −5.9% and −6.6% (faster in 23/24 and 22/24 quartets). CPU-time medians agree within two points. These exceed Cloud's −12.7%, −14.7% and −4.1%; different shapes and host, so I read them as the same effect, not a larger one.

### Routine alone (`scripts/micro.py`)

Identical 488-pair batches, alternating calls, minimum of 60: stock 31–41 µs per pair with both layers, streamed 9.8–10.0 µs. Single layer only: 14–17 against 4.4. Derivative only: 27–39 against 7.5. The routine is 3 to 4 times faster and saves 22–31 µs per pair.

### 9,000–12,000 unknowns

Two rotated quartets per case, two lanes running at once. The host was noisy during this stage and single quartets disagree by more than the effect, so wall time does not resolve the increment here. The last column is the saving implied by the pair count and the per-pair figure above.

| Case | Unknowns | Backend | Stock, s | Stock → stream, each quartet | Endpoint → joint, each quartet | Regular pairs | Implied saving from streaming |
|---|---|---|---|---|---|---|---|
| gap2big | 10,164 | hierarchical | 65 | +10.1%, −6.7% | +10.8%, −4.0% | 37,402 | 0.8–1.2 s (1.3–1.8%) |
| jitter6k | 12,000 | hierarchical | 58 | +2.4%, −7.1% | +1.4%, 0.0% | 60,446 | 1.3–1.9 s (2.3–3.2%) |
| mix9k | 8,593 | dense | 107 | −1.7%, −4.8% | +1.2%, +24.9% | 39,331 | 0.9–1.2 s (0.8–1.1%) |
| skew12k | 12,000 | hierarchical | 70 | +16.7%, +25.3% | −5.6%, +9.0% | 50,894 | 1.1–1.6 s (1.6–2.3%) |
| star10k | 10,126 | hierarchical | 53 | −4.3%, −21.1% | −7.3%, −17.0% | 37,617 | 0.8–1.2 s (1.6–2.2%) |

All 40 runs passed the product gate and reproduced one digest per arm. The number of regular pairs grows with the panel count while the rest of the solve grows faster, so the share shrinks with size, as Cloud expected.

### Rejected batches

*coarsebig* (conducting circle, 2,400 panels at 8.5 per wavelength; added after the first results) has every regular batch rejected and returned to stock (10,748 pairs). Three quiet quartets: stock → stream −0.6%, −1.0%, −1.9%; endpoint → joint +2.6%, +2.6%, +4.7%. The two comparisons disagree in sign, so I can say only that a rejected batch costs less than about 3%, not that it is free.

### First timing attempt (kept as a negative result)

The first small-case campaign ran two lanes at once and was too noisy to use: single quartets ranged from −34% to +45%, and stream alone looked 7.8% slower under forced compression. The quiet repeat reversed that. Both sets are in `results/`.

## 6. Cloud's evidence

Read, not re-run: the checksum list passes, the offline scorer reproduces every published table, and the 24 excluded timing runs are preserved with a clear incident record. Cloud's two-body numbers and mine differ by under 1% in the field error at the default seed; that difference is what moves one angle across the limit.

## 7. Concerns for any later integration

1. Rejection is per batch of 488 pairs. One out-of-range pair sends the whole batch back to stock. Accuracy is unaffected, but a mesh that mixes fine and coarse regions at one wavenumber could lose most of the gain. In my shapes batches were all accepted or all rejected, so this is untested.
2. The C entry point trusts its caller for buffer sizes. The Python adapter checks shapes and types; a direct caller would have no protection.
3. The loader is Linux-only research code with no manifest, ABI check or Windows build.
4. Counters are a module-level dictionary shared by all solves in a process.
5. The gain depends on the endpoint method for most of its size. Streaming alone would be a 3–8% change at small sizes and likely 1–3% at 10,000 unknowns.

## 8. Weaknesses of this review

- One Linux host. No Windows or macOS run. One compiler version, different from Cloud's.
- Large-case timing did not resolve the increment; the 1–3% figure is an estimate from pair counts and a micro-benchmark, not a measured end-to-end result.
- Nothing above 12,000 unknowns, and no multi-frequency or concurrent sweep.
- My first three "seed sets" on the two-body case changed only the validation draws and gave identical fields. The table in section 3 uses a corrected run that changes the fit seed.
- All-row audits used forced compression only. Automatic-mode runs were checked by the product gate and digest stability, not by my own dense audit.
- I did not rerun Cloud's cylinder series, bistatic, deep-null or high-contrast control studies; I only confirmed their records are internally consistent.
- Mixed accepted and rejected pairs inside one batch were tested at kernel level only.

## Files

`scripts/`: kernel test, micro-benchmark, solve driver, shapes, the three campaign scripts, analysis. `results/`: raw JSON lines for every run, `summary.txt`, `seeds.txt`, `kern.json`, `micro.json`. In `kern.json` the guard entry labelled "one pair beyond range in batch" is the accepted baseline batch and is expected to read false; the rejected case is the next entry.
