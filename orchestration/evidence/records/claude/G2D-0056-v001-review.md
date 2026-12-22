# G2D-0056 · Independent review of the smaller sheet workspace and the nested-media fit

**Disposition: approved as research.** The smaller workspace is numerically inert (bit-identical results everywhere I looked) and does lower peak memory, but on my sheets it recovers about a fifth of the extra memory that pairing costs, not the half Cloud measured at a larger size. The nested-media fit cleared the full-row failure on my own 12,000-unknown body. Automatic selection should stay on hold, as Cloud says.

Reviewed evidence: 26237556b2afaa3a93b0e29215744b52ff7bbb63 (checksum list passes), sheet sources from 0f802f6c, endpoint kernel 62f2efad, solver main 9031e3af.

Supporting files: https://github.com/14cole/20261028_GRIM/tree/8157cdb44aa1f8e0f3ee82b7a3fdf76d4780ab19/audits/claude-2026-12-20/ghost-2d-g2d-0056-review

Arms: *stock*; *paired* (two sheet kernels computed once, no endpoint kernel; Cloud's "dual"); *paired + kernel* (Cloud's "together"); each with and without the *smaller workspace* (Cloud's "light"). Running the smaller workspace on the stock path isolates it from pairing; the paired arm isolates it from the endpoint kernel.

## 1. Smaller workspace on shared sheet assembly

New shapes, fixed before any run and not used in my earlier review: a J-shaped sheet with a tightening curl (1,386 unknowns), two oppositely tapered sheets forming a narrow wedge (1,394), three separate sheets with one far away (1,376), and the three-sheet layout at 11,873 unknowns. The matched large case is my earlier four-sheet layout at 11,490 unknowns. All P1, 361 angles, both polarizations, one thread.

### Large matched sets

Three rotated sets per case, six arms per set, fresh processes.

| Case | Arm | Wall, s (median of 3) | Peak RSS, MiB | Peak vs stock |
|---|---|---|---|---|
| Four sheets, 11,490 | stock | 53.0 | 768 | – |
| | stock + smaller workspace | 51.6 | 768 | 0.0% |
| | paired | 42.6 | 881 | +14.7% |
| | paired + smaller workspace | 42.4 | 863 | +12.3% |
| | paired + kernel | 39.6 | 886 | +15.3% |
| | paired + kernel + smaller workspace | 40.5 | 871 | +13.4% |
| Three sheets, 11,873 | stock | 46.9 | 761 | – |
| | stock + smaller workspace | 49.8 | 761 | −0.1% |
| | paired | 36.9 | 873 | +14.7% |
| | paired + smaller workspace | 39.0 | 852 | +11.9% |
| | paired + kernel | 35.8 | 873 | +14.7% |
| | paired + kernel + smaller workspace | 35.4 | 849 | +11.5% |

Within each rotated set, the smaller workspace changed peak memory by:

| Case | On stock | On paired | On paired + kernel |
|---|---|---|---|
| Four sheets | 0, 0, 0 MiB | −17, −20, −18 | −24, −10, −8 |
| Three sheets | +1, −1, 0 | −20, −21, −21 | −21, −27, −24 |

- **The saving is real but small here:** 8–27 MiB of roughly 112 MiB extra, about a fifth. Peak stays 11.5–13.4% above stock. Cloud measured 89 of 176 MiB at 15,220 unknowns and 256 MiB at 29,937; the saving may grow with size, but I could not confirm "about half" at 11,500–11,900.
- **It does nothing without pairing**, as intended: stock peaks are unchanged to within 1 MiB.
- **It is independent of the endpoint kernel:** the saving is the same with and without it.
- **Speed is not established either way.** Per-set wall changes range from −8.5% to +12.4%. On the three-sheet case the stock and paired arms were slower with the smaller workspace in all three sets (+3% to +12%), on the four-sheet case mostly faster. Treat it as neutral within noise, with a possible small cost from the sliced residual checks.
- Field digests were identical across the three sets for every arm.

### Accuracy and equivalence

Every row of every column against same-mesh dense LU, both channels:

| Case | Arm | Field vs dense | Physical | Equilibrated | Misses |
|---|---|---|---|---|---|
| J-shaped sheet | stock | 1.3e-13 | 2.0e-13 | 2.0e-13 | 0 of 722 |
| | paired / + kernel | 5.2e-14 | 2.0e-13 | 1.9e-13 | 0 |
| Wedge | stock | 9.1e-14 | 1.5e-13 | 8.2e-14 | 0 of 722 |
| | paired / + kernel | 5.5e-14 | 1.5e-13 | 8.0e-14 | 0 |
| Three sheets | stock | 1.8e-13 | 3.6e-13 | 5.3e-14 | 0 of 722 |
| | paired / + kernel | 1.5e-13 | 3.6e-13 | 4.8e-14 | 0 |
| Three sheets, 11,873 | stock | 3.0e-12 | 5.9e-13 | 1.3e-13 | 0 of 722 |
| | paired | 4.1e-12 | 5.9e-13 | 9.7e-14 | 0 |

- **In every comparison the smaller-workspace arm reproduced its twin's fields bit for bit**: 9 small captures, the 11,873-unknown capture and 18 large timed pairs. Its rows in the table above are therefore identical to the rows shown.
- **Endpoint restoration is correct.** Field identity cannot prove this, because the density is zero at pinned endpoints. I hashed the projection weights each batch hands to the far-field step instead: they match stock exactly on every case and arm, and no weight row is zero, so the stored endpoint values are being put back.
- **Cancellation:** an interruption injected in the first, second or third error check propagates; a second solve in the same process then completes with fields identical to a clean run, with no cache left behind (six runs).
- **Four threads** reproduce the one-thread fields on two cases.

### Inactive paths, and one scope finding

Sheet beside a dielectric body, sheet beside a closed conductor, quadratic elements, and a dense-dispatched sheet all return stock fields and stock projection weights bit for bit.

**Scope finding (no numerical failure).** The deferred right-hand-side copy is not limited to the shared hierarchical P1 path that the source header and summary describe. It also ran on the dense, tile-compressed, quadratic and sheet-plus-conductor solves (two deferrals and two restorations each). Results were identical, but those paths gain nothing from it and were changed without being in the stated scope. A production version should gate it to the path it is meant for, or state and test the wider scope.

### Explicit gaps

- I produced no failure of the smaller workspace. The risk I could not exclude by test is structural: it keeps a reference to the live right-hand side and assumes nothing modifies it before projection. My weight hashes show that holds on every path I ran; it is not enforced (the array is not frozen).
- The prototype rewrites solver functions from their source text at run time. That is acceptable for research and unusable as an implementation.
- No case above 11,873 unknowns, no real memory pressure, no user-facing abort, no Windows.

## 2. Nested transmission fit

I did not review the 15-case panel in depth. I ran the fit with the retained-system check (Cloud's "guard" arm, without the scaling cache) on my own offset two-layer body, which is where I first reported the full-row failure.

| Case | Arm | Field vs dense | Physical | Equilibrated | Equilibrated misses | Max rank | Wall, s | Peak RSS |
|---|---|---|---|---|---|---|---|---|
| 2,000 unknowns | stock | 2.6e-12 | 6.8e-14 | 1.4e-13 | 0 of 722 | 45 | 7.7 | – |
| | new fit | 8.3e-13 | 9.3e-15 | 1.9e-14 | 0 | 49 | 8.0 | – |
| 12,000 unknowns | stock | 9.0e-11 | 2.5e-13 | **3.3e-12** | **722 of 722** | 47 | 65.6 | 1,199 MiB |
| | new fit | 1.5e-11 | 8.3e-14 | 1.6e-14 | 0 | 85 | 121.2 | 1,257 MiB |

- **The fit removes the inherited failure on an independent body**, and improves the field error sixfold. This agrees with Cloud's 15,000-unknown result.
- **Cost without the scaling cache is large:** wall nearly doubles (the angular stage goes from 9 s to 62 s), rank rises from 47 to 85, peak memory +5%. Cloud's cache is aimed at exactly that stage; I did not test the cache, so its equivalence and invalidation remain unverified by me. From the source, it reuses a field the stock solver already resets on every assembly and rebuild.
- **I could not reproduce the seed sensitivity.** Six fit seeds through my hook gave identical results on the small body, so my hook does not reach the draws that matter there. Cloud's own record of one failing seed in nine (field 1.53e-10 while the equilibrated error passed at 4.2e-13) stands as the reason not to select this automatically: on the fixed panel the worst field is 7.5e-11 against a 1e-10 limit, so the margin is thin and the residual gates do not guarantee the field target.

## Cloud's figures

Recomputed from the raw tables: the two-strip medians (118.66, 81.12, 81.75 s; 920, 1,096, 1,007 MiB), the three-strip pair (2,363 and 2,107 MiB), the fixed-panel counts (4,226 and 1,595 misses falling to zero; worst 6.06e-10 and 7.18e-9 falling to 5.44e-13 and 7.48e-11), and the nine seed trials. All match. The stock two-strip time is 118.7 s here against 72 s in the previous study on the same case, so absolute times are comparable only within one study.

## Weaknesses of this review

- Linux only, one shared four-core host; two timing lanes ran at once, and a small nested run overlapped part of the large timing.
- Largest sheet 11,873 unknowns; the memory saving may differ at Cloud's sizes.
- The nested fit was run on one body at two sizes, one seed in effect, without the scaling cache and without the scoped selection.
- Cancellation was injected at one point in the solve on one case.
- Cloud's test-suite logs, cylinder series, bistatic checks and the 12 inactive-family controls were read, not rerun.

## Files

- `scripts/shapes58.py` (new shapes; `shapes57.py`, `shapes56.py`, `mfs.py` hold reused ones), `one.py`, `campaign.sh`, `an58.py`, `peek.py`.
- `results/summary.txt` and raw `*.jsonl` records.
