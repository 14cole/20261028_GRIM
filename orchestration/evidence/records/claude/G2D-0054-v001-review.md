# G2D-0054 · Independent review of shared sheet assembly and the sampling changes

**Disposition: approved as research; I agree with Cloud's own conclusions.** Computing the two sheet kernels once is numerically sound and gave a 23–35% shorter solve on my own sheets, 25% at 11,490 unknowns, at the cost of 5–15% more peak memory. The two sampling changes are not worth keeping. Nothing here is ready to integrate.

Reviewed evidence: research record and source at 0f802f6c6c865bfead62ea69cb7e576017724836 (checksum list passes), frozen kernel 62f2efad, solver main 9031e3af.

Supporting files: https://github.com/14cole/20261028_GRIM/tree/45507a6fcb21ba4a4b56528db9d4a6a4759b3b40/audits/claude-2026-12-20/ghost-2d-g2d-0054-review

Arms: *stock*; *joint* (both polarizations requested in one traversal, no sharing); *shared* (joint plus one kernel evaluation for both, Cloud's "dual"); *combined* (shared plus the G2D-0051 endpoint kernel, Cloud's "together").

## My cases

Fixed before timing, none from Cloud's set, all nonsymmetric, P1, one thread, 361 angles, both polarizations.

| Case | Description | Unknowns |
|---|---|---|
| Taper | One bent sheet, four edges of very different length, steep linear impedance taper | 1,391 |
| Apart | Four separate sheets with four impedance laws, one of them far from the rest | 1,225 |
| Sweep | The same four sheets at two frequencies in one request | 1,227 |
| Sheet and body | A tapered sheet beside a dielectric body (should be excluded) | 1,282 |
| Sheet and conductor | A tapered sheet beside a closed conductor (should be excluded) | 980 |
| Taper, quadratic elements | Should be excluded | 929 |
| Apart, large | Four sheets, automatic dispatch | 11,490 |
| Apart, mid | Four sheets, automatic dispatch | 6,932 |

## Accuracy: every row of every column against same-mesh dense LU

| Case | Arm | Field change vs stock | Field vs dense | Physical | Equilibrated | Misses |
|---|---|---|---|---|---|---|
| Taper | stock | – | 4.3e-13 | 2.3e-13 | 1.4e-13 | 0 of 722 |
| Taper | shared / combined | 3.8e-13 | 2.9e-13 | 2.2e-13 | 1.2e-13 | 0 |
| Apart | stock | – | 5.0e-13 | 4.5e-13 | 3.6e-13 | 0 of 722 |
| Apart | shared / combined | 4.8e-13 | 1.4e-13 | 4.5e-13 | 3.5e-13 | 0 |
| Sweep | stock | – | 5.2e-13 | 4.7e-13 | 2.0e-13 | 0 of 1,444 |
| Sweep | shared / combined | 5.0e-13 | 1.8e-13 | 5.0e-13 | 1.9e-13 | 0 |
| Apart, large | stock | – | 2.2e-12 | 3.5e-13 | 1.2e-13 | 0 of 722 |
| Apart, large | shared / combined | 2.6e-12 | 2.0e-12 | 3.6e-13 | 9.9e-14 | 0 |

- **No numerical failure, new or inherited, on any sheet case.** Both output channels were checked; field figures are relative to each channel's peak.
- **The sharing itself is exact to rounding.** I compared every shared block with the two stock single-polarization blocks for the same rows and columns (519 blocks, 4.0 million entries): the first polarization is bit-identical and the second differs by at most 2.6e-16 of the block peak.
- **The field change comes from requesting the pair together, not from sharing.** The joint arm without sharing gives the same fields as the shared arm, and on the taper it changes one operator rank (16 to 17). The result is therefore not byte-stable against stock, and the change grows with size (2.6e-12 at 11,490 unknowns, comparable to each arm's own distance from dense). It stays well inside the gates here.
- **Exclusions hold.** Sheet with dielectric body, sheet with conductor and quadratic elements never entered the shared path and reproduce stock bit for bit on the joint and shared arms. At 6,932 unknowns automatic dispatch chose the dense solver, so sharing never ran and the result is bit-identical.
- **Reciprocity and power.** Bistatic grids (24 incidences × 360 observations × two channels) on Taper and Apart: all arms within 4.0e-13 of dense; reciprocal exchange defect at most 4.5e-13 of peak on every arm (3.9e-16 for dense); the scattered-power to forward-amplitude ratio matches dense to 13 digits. I did not calibrate the solver's amplitude constant, so I confirm agreement with dense, not passivity in absolute terms.

## Speed and memory

Fresh processes, rotating order, three pairs per case.

| Case | Arm | Wall per pair | Median | Assembly | Peak RSS, MiB |
|---|---|---|---|---|---|
| Taper | shared | −12.3, −27.5, −31.9 | −27.5% | −41.3% | 170 → 179 (+4.8%) |
| Taper | combined | −20.9, −39.6, −34.4 | −34.4% | −52.3% | 170 → 179 (+5.0%) |
| Apart | shared | −22.7, −23.0, −23.4 | −23.0% | −34.6% | 163 → 171 (+5.1%) |
| Apart | combined | −31.3, −30.3, −31.0 | −31.0% | −45.6% | 163 → 171 (+4.7%) |
| Sweep, two frequencies | shared | −35.7, −25.4, −22.1 | −25.4% | −36.8% | 165 → 174 (+6.0%) |
| Sweep, two frequencies | combined | −32.6, −34.7, −27.1 | −32.6% | −48.0% | 165 → 174 (+6.0%) |
| Apart, large (11,490) | combined | −28.5, −25.3, −21.0 | −25.3% | −38.1% | 768 → 881 (+15.4%) |
| Sheet and body (excluded) | shared | −2.3, −1.0, +0.9 | −1.0% | −0.9% | 171 → 171 |
| Apart, mid (6,932, dense chosen) | combined | −3.4, −2.8 | −3.1% | – | 1,734 → 1,732 |

- All 21 pairs on eligible sheets were faster. This agrees with Cloud's 15 of 15 and their −26.7% at 15,220 unknowns; their paired medians, family medians, win counts and audit maxima all recompute exactly from the raw tables.
- **The gain exists only when the hierarchical solver is selected.** The excluded case is flat, as it should be, and the mid-size case solved densely gains only the small endpoint-kernel share.
- **Memory grows with size:** about +5% near 1,300 unknowns and +15.4% at 11,490, in line with Cloud's +18.6% at 15,220. The trend is upward and unexplained; Cloud's call for allocation profiling is right.

## Memory admission with one operator pending

Same large case under shrinking solver allowances, one run per arm:

| Allowance | Stock peak RSS | Combined peak RSS | Pairing | Wall, stock → combined |
|---|---|---|---|---|
| 2.9 GiB | 768 MiB | 881 MiB | used | 49.4 → 36.7 s |
| 2.0 GiB | 769 | 881 | used | 55.0 → 40.7 |
| 1.4 GiB | 768 | 881 | used | 52.2 → 36.9 |
| 1.0 GiB | 571 | 580 | declined | 52.2 → 51.7 |
| 0.7 GiB | 402 | 405 | declined | 59.2 → 55.9 |

The existing plan already reserves for two operators, the prototype only pairs when that plan allows it, and when declined it runs the stock path. Peak RSS stayed below the allowance in every run. I could not make it overrun. I did not test real memory pressure from other processes.

## Cache ownership, cleanup and refusal

- **Failure injected inside a shared query** (Apart, shared arm): an out-of-memory error on the first or fifth query makes the solver abandon the pair and assemble independently; the result is bit-identical to stock and passes. An interruption or an unrelated error propagates unchanged. In all four runs no oracle was left holding a cache.
- **Threads:** eight four-thread runs reproduced the one-thread field digests exactly, with the same number of shared blocks.
- **Source reading, not failures observed:**
  1. The cache is attached to the two oracle objects, not to the calling thread. Two concurrent paired queries on the same pair would overwrite each other's cache. The stock paired path has the same design, and my runs show identical results, but I have not proved the builder never issues such queries concurrently. A production version should make ownership explicit.
  2. The prototype stores the second polarization's inputs on the assembly session and never clears them. It is guarded by mesh identity and my two-frequency request passed all 1,444 columns, but it is state that outlives its use.
  3. The 16 MiB block limit silently falls back to two separate evaluations; that is safe but means large blocks are not shared.

## The two sampling changes

I did not rerun them. From Cloud's tables: −0.70% and −2.43% family medians, 27 and 31 of 48 pairs faster, worst case medians +5.11% and +2.69%, all 34,656 dense comparisons passing. The signs are mixed and the size is within run-to-run variation, which my own pairs show can be several points. Dropping both is the right call. The 768-side cylinder result (all three compressed arms failing the equilibrated limit on 722 of 722 columns) is an inherited failure worth keeping as a stress case.

## Inherited findings, separate from this change

- Cloud's full-row check on the 15,000-unknown offset dielectric body fails the equilibrated limit on 722 of 722 columns at 4.58e-12 on both arms. This matches what I measured on my own 12,000-unknown version (3.3e-12) and confirms the sampled physical check could not see it.
- On my 6,932-unknown sheet, automatic dispatch with a 3.4 GiB allowance chose the dense solver and took 54 s; with 1.2 GiB it chose the hierarchical solver and took 25 s, passing its gates. Dense was chosen where it is over twice as slow. I did not audit the 1.2 GiB hierarchical result against dense, so this is a selection observation, not an accuracy claim.

## Weaknesses of this review

- Linux only, one shared four-core host, two timing lanes at once for the small cases.
- My largest sheet is 11,490 unknowns; I did not reach Cloud's 15,220 or 29,937.
- One run per arm in the allowance table; no external memory pressure; peak location not profiled.
- Fault injection used one case and four faults, all raised from inside an oracle query; I did not interrupt the native kernel itself or test cancellation through the user-facing abort.
- No junctions between sheets, no sheet meeting a conductor end to end (the solver refuses open conductors), no Windows.
- Cloud's 188-test runs, cylinder series and stress table were read, not rerun.

## Files

- `scripts/shapes57.py`, `one.py`, `campaign.sh`, `stage2.sh`, `an57.py`: solves, audits, probes, faults, timing. `scripts/bist.py`, `bist_an.py`: bistatic checks.
- `results/summary.txt` and the raw `*.jsonl` records.
