# Independent review of GHOST 2-D PR #61 (direct flux) and PR #62 (tile integrity)

Date: 2026-12-14/15. Reviewer branch: `claude/stoic-johnson-3i6k4f`.

| Revision | Commit | Worktree used |
|---|---|---|
| main | `1e208f417a5cfd4f0b3f2d295d0ca1ebbe81eee5` | detached |
| PR #61 `ghost-2d/direct-flux` | `5c1a5f087637451924dfcda4d5a389487ee26cc1` | detached |
| PR #62 `ghost-2d/tile-integrity` | `b7e6c473bc99ae7a37f44a7ace6cf7264e719cb7` | detached |
| combined | local merge of both PR heads onto main, never pushed, no branch | detached, disposable |

Host: Linux x86-64, 4 cores, 15 GiB, Python 3.13, NumPy 2.4.6, SciPy 1.17.1.
No Windows or macOS execution: everything said about Windows below comes from reading hosted CI job logs.
Product code was not modified. Every fault injection and every measurement hook is an in-memory patch inside the scripts in `scripts/`.
Main, both product branches and both PRs were left untouched; nothing was merged.

## 1. Verdicts

| Item | Verdict |
|---|---|
| PR #62 tile integrity | **Approve.** Does what it claims. No silent acceptance after the checksum exists in 780 injected runs. Cost 3-6 % wall time, no memory cost. Follow-ups are optional. |
| PR #61 direct flux | **Approve as an experimental, off-by-default option, after two small corrections** (finding M61-1 and M61-2). The mathematics and the kernel are correct; the flag-off path is bit-identical to main. Do not promote to default. |
| Combined | **Compatible.** 158 tests pass with both settings on and with both off; fault detection and Automatic recovery behave on the combined tree exactly as on PR #62. See section 5 for the audit commands. |
| Defaults | Keep standard compression default, projection opt-in, direct flux opt-in. No threshold needs to change. |

## 2. Findings by severity

No critical and no high-severity finding.

### Medium

**M61-1. Turning the flag on changes coefficients that do not use the direct formula.**
When a mesh is eligible, `_assemble_multi` reserves six more accumulators (`n_acc += 6`), which changes `_assembly_tile_size` (for example 284 -> 248 and 216 -> 199 on rotated80). The assembly tile boundaries decide the per-tile graded quadrature order, so entries of pairs that keep the weak form change too: 9,068 entries, up to 5.7e-10 relative, with the direct selection forced off. At field level the effect is small (2.6e-14 / 5.0e-14 on rotated80 dense; the "retile-only" column of `raw/coverage61/SUMMARY.md` shows it in every eligible case), so this is not an accuracy problem. It does contradict the statement that near, singular and ineligible interactions retain their existing treatment, and it makes on/off comparisons measure two effects at once.
Corrective action: make the tile size independent of the flag (size the tiles as if the extra accumulators were absent, or always reserve them).
Reproduce: `scripts/tx.py <p61>/tools/GHOST geometries/rotated80.geo 1.46 meters dense out.json env=GHOST_2D_DIRECT_FLUX:1 fluxcount=1 fluxsel=off` against the same command with `GHOST_2D_DIRECT_FLUX:0`; `fluxtile=keep` isolates the opposite effect.

**M61-2. The Windows CI never runs a solve with the flag on.**
`GHOST_2D_DIRECT_FLUX` does not appear in any of the ten Windows job logs. The DLL hash matches the manifest and `ghost_far_flux_p1` is among the validated symbols, and the six new unit tests pass, but the one test that calls the native kernel `continue`s silently when the table or library is unavailable, and the foil2 audit in that workflow runs with the flag off. So on Windows the native flux kernel has at most been called by one unit test, and there is no evidence that a flagged solve works there.
Corrective action: add one flagged solve to the Windows job (an eligible case, compared with a dense LU), and make the native unit test fail, or report a skip, when the library is missing.

**M62-1. Corruption before the worker checksum is still accepted (inherent, same as main).**
The checksum is taken after compression in the worker. Damage to raw coefficients before that point is hashed as if valid: 21 of 30 injected runs on PR #62 were accepted with field errors from 1.1e-9 to 7.6e-3 (the other 9 were below 1e-9), identical to main. A second member of the same class: an operator that is wrong only while the polynomial projection reads it and is restored afterwards (3 component scenarios, errors 3.8e-5 to 1.1e-4). This is a limit of any checksum design, not a defect of the PR, but the PR text should say so. The opt-in projection check and the sampled residuals are the only protections for this window.
Optional mitigation: after assembly, re-evaluate a few random entries per tile through the oracle and compare with the stored tile (catches rows, columns and rank-one damage; cannot catch a single entry).

### Low

**L62-1. State outside the tile payload is not covered.** `row_max`, `row_norm`, `row_error`, `compression_rows` are not hashed. Damaging them after assembly had no effect on the result in 27 runs (bit-identical fields), because they are no longer read. `_sheet_scaling` could not be exercised (no case in my set carried it at the hook). The inverse and the dense LU are not hashed either; the residual checks cover those.

**L62-2. Redundant work that could pay for the feature.** (a) `finalize` scans "during assembly" and `_build` scans "before factorization" back to back with nothing in between for in-memory operators. (b) The spool still computes SHA-256 on write and on reload, through `tobytes()` copies, and then the CRC scan runs over the same bytes "after partner reload". SHA-256 costs 0.10-0.12 s per 126 MiB against 0.04-0.05 s for the CRC scan. Dropping SHA-256 (the CRC interval worker -> reload is a superset of the disk interval) and one of the adjacent scans would recover roughly the whole measured overhead. See section 6.

**L61-1. The benefit is confined to very fine meshes.** Eligibility needs |k|h <= 0.05, about 126 panels per wavelength in the medium. In 39 eligible coverage cases (2,272-16,724 unknowns) ranks did not change, wall time changed by -10 % to +7 % (noise level), coefficient evaluations fell 0-9 %. The large gain (6.3x time, 8x memory) appears on the 520-panels-per-wavelength benchmark, where the weak form's roundoff (growing like eps (r/h)^2) exceeds the compression tolerance. That is a real and correctly diagnosed effect, but it should be described as removing a pathology of over-resolved meshes, not as a general speed-up.

**L61-2. Dense LU is faster than either compressed path at these benchmark sizes.** 8,320 unknowns: dense 22.8 s (2.28 GiB), compressed flag-on 27.2-27.9 s (0.55 GiB), compressed flag-off 172-178 s (4.5 GiB). 4,160 unknowns: dense 4.9 s, compressed 10.2-10.4 s either way. The flag makes the compressed path the low-memory choice it should be; it does not make it the fastest choice below about 10k unknowns.

**L61-3. "Slightly worse" cases.** With the flag on, 12 of 39 eligible cases are further from the flag-off dense LU than with the flag off (worst ratio 2.3x: d_three 5.3e-12 -> 1.2e-11; largest value rt_100 7.2e-10 -> 8.6e-10), 26 are closer, one equal. Dense flag-on versus dense flag-off differ by at most 7.2e-13. Entry-level references show the direct formula is the accurate one (section 4.2), so these movements are compression-tolerance scatter, not a loss of accuracy. All remain far inside the acceptance gates.

**L61-4. Strongly attenuating media.** The native `KernelTable` rejects some attenuating wavenumbers (k = 1.3-0.9j at gap 3 and 12, k = 0.5-0.45j at gap 12, "Polynomial validation failed"); the code then uses the SciPy path, which was accurate to 2.0e-14. Correct behaviour; worth a test so it stays that way.

**L-CI. Windows evidence is log inspection only.** See section 7.

## 3. PASS 1 - PR #62

### 3.1 What was reproduced

| Codex statement | My result |
|---|---|
| main accepts 1 % dense-tile damage after factorization, VV error 3.925e-5 | 3.925e-5, accepted (identical) |
| PR #62 rejects dense, left, right | rejected: "Compressed tile (7, 6) changed before solution release" and equivalents |
| clean fields bit-identical main vs PR #62 | yes (all clean runs) |
| worst error vs dense LU 4.95e-13 | 4.948e-13 |
| runtime 11.82 -> 12.39 s (+4.9 %), RSS 274.12 -> 274.21 MiB | 14.04 -> 14.84 s (+5.7 %; my harness also estimates the condition number), RSS 283.1 -> 283.1 MiB |
| Automatic recovery reproduces the clean solution bit for bit | yes: replay result 4.97e-13 vs dense, identical to a clean tiled run |
| damaged retry stops and keeps both errors | yes: `OperatorIntegrityError` (tile) with `__cause__` `OperatorIntegrityError` (hierarchical permutation layout) |

### 3.2 Fault campaign (rotated80 1.46 GHz 2,896 unknowns unless stated; tiles forced with `GHOST_HMATRIX_MIN_UNKNOWNS=0`)

Classification: *stopped* = exception; *silent* = accepted with field error >= 1e-9 against dense LU; *ok* = accepted, error < 1e-9; *bitwise* = accepted and bit-identical to the clean run.

| Campaign | Revision | Runs applied | Stopped (integrity) | Silent | ok / bitwise |
|---|---|---:|---:|---:|---|
| A: every stage x dense/left/right/diagonal, both polarizations (in-memory TE and spooled TM) | PR #62 | 88 | 80 | 0 | 8 bitwise (damage after the final release check of a finished solve) |
| A | main | 51 | 0 | 36 | 15 ok |
| B: entry 1e-9 and 1e-14, row, column, rank-one, NaN, bit 0/30/62, scale, zero at worker / post-assembly / post-factor / during solve | PR #62 | 132 | 129 | 0 | 3 bitwise (zeroing an entry that was already zero) |
| B | main | 4 | 0 | 2 | 2 ok |
| C: order, group ids, local ids, groups, tile order, tile swap (with and without swapping checksums), tile drop, checksum table, row statistics | PR #62 | 75 | 51 | 0 | 24 bitwise (row statistics only, see L62-1) |
| C | main | 21 | 3 (other errors) | 5 (up to 3.0 relative) | 13 |
| D: raw coefficients **before** the checksum | PR #62 | 30 | 0 | **21** | 9 ok |
| D | main | 12 | 0 | 8 | 4 ok |
| E: PEC (native oracle), sheet + dielectric, P2 | PR #62 | 93 | 90 | 0 | 3 bitwise (row statistics) |
| E | main | 5 | 0 | 3 | 2 ok |
| F: Automatic profile, hierarchical damage -> tiled replay, then damage/failure of the replay | PR #62 | 48 | 33 | 0 | 10 ok + 5 stopped by the injected failure itself |
| F | combined | 23 | 9 | 0 | 9 ok + 5 stopped by the injected failure |
| F | main | 10 | 0 | 2 (3.9e-5) | 8 ok |
| G: four assembly workers, bistatic, two frequencies | PR #62 | 20 | 19 | 0 | 1 ok (no-op) |
| G | combined | 10 | 10 | 0 | |
| G | main | 9 | 0 | 8 differ from clean, accepted | 1 bitwise |

Stages after the checksum: worker result, store, before finalize, after assembly, inside factorization, after factorization, at each solve call, inside matrix products, after the solve, at release. Every applied payload or placement fault on PR #62 and on the combined tree was stopped (350 in A-E, 71 in F-G) or provably harmless.
Messages seen: 153x "changed before solution release", 90x "before factorization", 62x "during assembly", 13x "after partner reload", 26x "layout changed", 6x "placement changed".

Distinction requested by Codex:
- **Before the initial checksum** (campaign D and the transient projection case): not detected, same as main. This is M62-1.
- **After the initial checksum**: no silent acceptance found.

One result needed a second look: in the Automatic replay, single "worker" faults were accepted with a clean answer. Confirmation runs (`raw/replay_confirmation/`) show the damaged payloads were never stored: they belonged to admission pilot compressions that are discarded. Damaging every worker result in the same setting stops "during assembly".

### 3.3 Automatic recovery, cancellation, admission, cleanup

| Scenario (PR #62 and combined, identical outcomes) | Outcome |
|---|---|
| hierarchical permutation or low-rank block damaged | warning, tiled replay, clean answer (4.97e-13) |
| replay damaged once when tiles are the first choice | detected, replayed, clean answer |
| replay damaged every time | stops; tile error chained to the first tile error |
| replay damaged after hierarchical damage (27 stage/target combinations) | stops; `__cause__` is the hierarchical `OperatorIntegrityError` |
| replay raises `MemoryError` or `HMatrixRejected` | propagates with the hierarchical integrity error as `__cause__` |
| replay cancelled (`KeyboardInterrupt`) | propagates immediately, no chain, not swallowed |
| RAM budget 0.30 / 0.40 GiB | `MemoryError` from admission ("Hierarchical-to-tile fallback needs 0.313 GiB; 0.300 GiB allowed" / retained-storage cap), integrity error chained |
| scratch files after any of the 1,000+ runs | none left in the per-run temporary directory |

### 3.4 Paired storage and polynomial projection

End to end, the spooled TM partner is exercised in every rotated80 run (damage before the spool write is caught "after partner reload"). Polynomial projection could not be reached end to end (the certified adaptive workflow did not select it on any of my cases), so it was tested at component level with `scripts/tproj.py` (24 scenarios, 360 -> 180 unknowns): PR #62 stops 21 (18 integrity errors, 3 file SHA / truncation errors) and accepts 3 transient ones (M62-1); main accepts 21 with errors up to 0.36.

### 3.5 Cost (fresh processes, alternating order, quiet machine)

| Case | Unknowns | Workers | main median s | PR #62 median s | Change | Peak RSS main / PR #62 MiB | Runs each |
|---|---:|---:|---:|---:|---:|---|---:|
| rotated80 | 2,896 | 1 | 14.04 | 14.84 | +5.7 % | 283.1 / 283.1 | 4 |
| rotated80 | 2,896 | 4 | 24.74 | 24.19 | -2.2 % | 325.5 / 321.1 | 3 |
| bulk dielectric, 160 ppw | 8,588 | 1 | 89.51 | 92.22 | +3.0 % | 1396.0 / 1395.9 | 3 |
| bulk dielectric, 160 ppw | 8,588 | 4 | 87.43 | 96.67 | +10.6 % (range 86.8-92.3 vs 88.6-98.8) | 1465 / 1471 | 3 |

Run-to-run spread is about +-5 %, so individual rows are not significant beyond that; the four-worker rows in particular overlap. My harness pins BLAS to one thread through the environment, so "4 workers" means four assembly workers. A third case (bodies600 with forced tiles) is rejected for rank > 256 on main and PR #62 alike and gave no timing.

Deterministic part, measured directly on a live operator (`scripts/crcbench.py`): one full scan of 126 MiB takes 41-49 ms (2.6-3.0 GiB/s), no RSS growth. A solve performs about seven scans (two operators x assembly, factorization, release, plus partner reload) plus the worker checksums: about 0.35-0.4 s of 14 s, i.e. 2.5-3 %. So **4.9 % is representative**; the true cost is 3-6 % of wall time and zero memory.

## 4. PASS 2 - PR #61

### 4.1 Derivation

With the product's convention n = (-t_y, t_x) (normal = the same rotation J of the tangent on both panels), for a radial G with Hessian H:
n_x^T H n_y = tr(H) (t_x . t_y) - t_x^T H t_y, and tr(H) = -k^2 G away from the source. Writing a = n_x . r_hat, b = n_y . r_hat gives the implemented kernel
`-k^2 G a b + (G'/r)(n_x . n_y - 2 a b)`.
Integrating the t_x^T H t_y term by parts along both curves moves the derivatives onto the basis functions and gives the weak Maue form `integral integral G phi' psi' - k^2 (n_x . n_y) integral integral G phi psi`; the endpoint terms vanish exactly when both hats are complete and continuous (they are zero at both ends of their support). Three conditions are therefore necessary: complete hats, normal tied to tangent by the same rotation, and no singularity on the integration path.

Numerical confirmation in 50-digit arithmetic with exact geometry (`raw/entries/identity.json`), k = 2, 0.05, 30, 2-0.3j, 3-3j, 40-1j:

| Configuration | |direct - weak| / |direct| |
|---|---|
| complete hats | 1e-41 ... 1e-48 |
| one panel of the observation or source hat missing | 17 ... 220 |
| source normal flipped relative to its tangent | 1.8 ... 82 |

So the identity is exact, and the eligibility conditions "complete source masks, closed loops, consistent orientation" are necessary, not conservative. The product always builds the normal from the tangent, so the orientation condition is met by construction; mixed clockwise/counter-clockwise loops were tested and agree. Material factors and the complex-k convention (Re k > 0, Im k <= 0) are applied outside the kernel exactly as for the weak form; lossy and attenuating cases agree with the reference (below).

### 4.2 Entries against a 30-40 digit reference (`scripts/fx_entries.py`, product assembly routine)

| Case | k | k h | max r/h | Weak-form error median / max | Direct error median / max | Unchanged above reach |
|---|---|---:|---:|---|---|---:|
| two ellipses, 40 nodes | 2 | 0.031 | 39 | 1.9e-13 / 1.2e-12 | 1.5e-16 / 5.5e-16 | 0 |
| distorted, 120 | 2 | 0.018 | 88 | 3.0e-12 / 4.1e-11 | 1.5e-16 / 4.4e-16 | 0 |
| distorted, 120 (k h too large) | 8 | 0.072 | 88 | 2.2e-13 / 1.8e-12 | same as weak (ineligible) | all 30,932 |
| distorted, far pair, 400 | 0.5 | 0.0013 | 815 | 2.5e-11 / **2.7e-9** | 2.0e-16 / 3.8e-15 | 0 |
| mixed orientation, lossy | 2-0.3j | 0.022 | 64 | 1.5e-12 / 9.7e-12 | 1.7e-16 / 4.4e-16 | 0 |
| nested | 1 | 0.011 | 71 | 6.9e-13 / 9.3e-12 | 1.5e-16 / 4.3e-16 | 0 |
| quadrilaterals, 160 | 1.5 | 0.0087 | 124 | 1.5e-12 / 8.5e-11 | 1.4e-16 / 4.4e-16 | 0 |
| quadrilaterals, 800 | 4 | 0.0046 | 452 | 1.1e-11 / 1.8e-10 | 1.6e-16 / 4.1e-16 | 0 |
| three bodies, attenuating | 3-1.5j | 0.045 | 83 | 3.4e-13 / 3.2e-12 | 1.5e-16 / 5.2e-16 | 0 |

- The direct formula is accurate to roundoff everywhere; the weak form loses digits like eps (r/h)^2.
- **Continuity at the cutoff:** the jump between neighbouring pairs on either side of the selection distance is at most 9.7e-12 relative, and it is the weak form's own error (the direct side is at 8e-16).
- **Rank:** the far block of the 400-node case has numerical rank 389 at 1e-12 with the weak form and 11 with the direct form. The rank reduction is removal of roundoff noise, not loss of information.
- **Native vs SciPy** (`scripts/fx_native.py`, 108 rows): native kernel within 2.8e-14 of a same-node multiprecision sum, SciPy path within 2.0e-14; masked pairs exactly zero; the other outputs of the far kernel are bit-identical with and without the flux accumulator.
- Symmetry of the assembled block: about 1e-15 either way.

### 4.3 Coverage in full solves (63 cases, `raw/coverage61/SUMMARY.md`)

Seven variants per case: main, PR #61 flag off, flag on, flag on with selection forced off, flag on with tile size kept, dense flag off (reference), dense flag on.

| Check | Result |
|---|---|
| flag off vs main | bit-identical fields in 63 of 63 |
| unsupported configurations with the flag on | bit-identical to flag off in 24 of 24: PEC, IBC, impedance sheet, sheet + dielectric bridge, coated PEC, touching dielectrics with junctions, P2, P3, cases with |k|h > 0.05 everywhere |
| eligible cases | 39: asymmetric bodies, nested, three bodies, gaps from 2e-2 to 5e-6, rotated, high permittivity, lossy, lossless, magnetic, thin layers, 0.3-5 GHz, two-frequency sweep, bistatic, four workers, tiles, projection check, weighted experiment |
| flag on vs dense LU | worst 8.6e-10 (rt_100; 7.2e-10 with flag off); 26 closer than flag off, 12 further, 1 equal |
| dense flag on vs dense flag off | <= 7.2e-13 |
| partial eligibility (some regions over the k h limit) | works: rt_100 251/354 plans, rt_lossy 156/370, rotated80 at 5 GHz 140/311 |
| ranks, time | unchanged ranks; time within noise; coefficients 0-9 % fewer |
| largest case, 16,724 unknowns nested at 160 ppw | on vs off 4.9e-12; 132.3 s vs 132.7 s; 1,431 vs 1,438 MiB; coefficients 105.7 M vs 115.9 M (no dense reference by design) |
| reciprocity defect of bistatic fields (rotated80, nested) | 2.4e-6 / 3.1e-6 and 9.0e-8 / 1.1e-7, identical to three digits for dense, flag off and flag on |

### 4.4 Benchmark driver (4 workers unless stated; fresh processes; alternating order; seeds 501782, 7, 990017)

| Case | Mode | Seconds (three seeds) | Peak RSS MiB | Max operator / inverse rank | Coefficients | Retained operator MiB (two pol.) | Error vs dense (VV / HH) |
|---|---|---|---|---|---:|---|---|
| apart520, 8,320 | dense LU | 22.8 | 2,281 | | | | reference |
| | flag off | 178.4, 173.9, 171.9 | 4,459-4,570 | 250 / 54 | 50.85 M | 181 + 181 | 2.56e-12 / 2.80e-12 |
| | flag on | 27.9, 27.7, 27.2 | 541-554 | 35 / 54 | 12.19 M | 119 + 118 | 2.46e-12 / 3.14e-12 |
| | flag off, 1 worker | 231.9 | 2,517 | 250 / 54 | 50.85 M | | same |
| | flag on, 1 worker | 31.3 | 440 | 35 / 54 | 12.19 M | | same |
| probe17, 8,704 | dense LU | 23.9 | 2,486 | | | | reference |
| | flag off | 30.4, 30.4, 29.7 | 585-615 | 36 / 61 | 14.26 M | 127 + 121 | 8.19e-11 / 3.19e-11 |
| | flag on | 31.2, 30.7, 30.1 | 555-616 | 36 / 61 | 13.92 M | 127 + 121 | 3.31e-11 / 6.98e-12 |
| | flag on, 1 worker | 35.4 | 461 | 36 / 61 | 13.92 M | | same |
| apart260, 4,160 | dense LU | 4.9 | 672 | | | | reference |
| | flag off / on | 10.4 / 10.2 | 322 / 331 | 32 / 51, 33 / 51 | 4.73 M / 4.68 M | 51 + 50 | 1.21e-11 / 6.72e-12 -> 6.32e-12 / 4.72e-12 |
| apart1040, 16,640 | flag on (two seeds) | 67.3, 67.4 | 1,161, 1,072 | 36 / 56 | 31.45 M | 282 + 280 | no reference (dense deliberately not run) |

Stage times (seconds, summed over workers where parallel): apart520 flag off assembly 222 (1 worker), flag on 24.7; factorization 2.1-2.2 and solve 0.3-0.4 in both. The whole gain is in assembly.
Codex's numbers reproduce (160.6 -> 26.7 s, 4,494 -> 578 MiB, ranks 250 -> 35, 50.85 M -> 12.19 M, errors 2.80e-12 -> 3.14e-12 and 8.19e-11 -> 3.31e-11, 66.4 s / 1,044 MiB at 16,640). The validation seed has no effect on any reported number. One probe17 flag-off single-worker run was lost to a container restart and repeated.

## 5. PASS 3 - Combined tree

- `python -m unittest discover -s tests -v`: 158 tests OK with `GHOST_2D_DIRECT_FLUX=1 GHOST_HMATRIX_PROJECTION_CHECK=1`, and 158 OK with neither set (main 142, PR #61 148 with and without the flag, PR #62 152 with projection 0 and 1). All executed here on Linux.
- Fault injection on the combined tree: 10 of 10 tile faults stopped; Automatic recovery scenarios identical to PR #62 (section 3.3).
- Direct flux with tiles, with the projection check and with the weighted experiment: covered on PR #61 (`rotated80_tiles`, `_proj`, `_w` rows), all within 2.1e-12 of dense.

Audit commands (Linux, executed here; all exit 0). "both" = combined tree with `GHOST_2D_DIRECT_FLUX=1 GHOST_HMATRIX_PROJECTION_CHECK=1`, "plain" = combined tree with neither, and main for comparison. Error is the driver's relative peak error against its own dense reference.

| Command | Unknowns | main (VV / HH) | combined plain | combined both | Note |
|---|---:|---|---|---|---|
| `foil2 audit` | 4,162 | 9.18e-13 / 5.33e-13 | identical | identical | not eligible for direct flux; projection check changes nothing; inverse rank 74 |
| `sheet40 audit --degree 3 --sheet-pair disk` | 4,711 | 5.55e-11 / 1.02e-13 | identical | identical | on all three trees the driver reports `sheet_pair: separate`, scratch 0 bytes and a TM fallback ("sampled hierarchical operator error exceeds the release limit"), as in the Windows logs: **this command does not exercise disk pairing** |
| `rotated80 audit --experiment weighted` | 2,896 | 4.61e-12 / 1.35e-12 | identical | 5.27e-12 / 7.34e-13 | eligible: direct flux changes the result at the 1e-12 level; inverse rank 87 in all |

No regression relative to main: with both settings off the combined tree reproduces main's numbers digit for digit on all three commands.

## 6. PASS 4 - Additional investigation

### 6.1 Parallel checksum scanning

Measured on a live tiled operator (126 MiB, 64 tiles, 75-79 arrays), reusing the product's `_tile_crc` per tile from a thread pool:

| | 1 thread | 2 threads | 4 threads | RSS growth |
|---|---:|---:|---:|---|
| TE operator (15 of 79 arrays contiguous) | 55 ms | 29 ms | 19 ms | 0 |
| TM operator (all contiguous) | 44 ms | 22 ms | 12 ms | 0 |

zlib releases the interpreter lock, so the speed-up is real (2.9-3.6x at four threads, better than Codex's 1.8x) and costs no memory; results are identical to the serial scan. End to end it would save about 0.2 s of 14 s (1.5 %) at 2,896 unknowns, about the same fraction at 8,588. Worth doing only if it stays simple: per-tile tasks, `checkpoint()` in the consuming loop so cancellation is still honoured between tiles, first mismatch raised in canonical order so messages stay deterministic. It must use the existing thread budget. The cheaper wins are in L62-2.

### 6.2 Projection roundoff allowance

Present rule: `bound = limit + 32 eps max(m, rank, 1) ||expected||`.
I traced every comparison of six solves (386 comparisons; dielectric P1 and P2, PEC, sheet + dielectric, two frequencies) and measured the real roundoff by repeating the products in 80-bit arithmetic and the recompression without truncation (`scripts/tallow.py`, `raw/allowance/`):

| Quantity (maximum over all comparisons) | Value |
|---|---|
| real roundoff / present allowance | 0.024 |
| real roundoff / truncation limit | 2e-4 |
| present allowance / truncation limit | 0.21 (median about 0.002-0.14 by case) |
| real roundoff / (eps ||expected||) | 217 |
| ||basis||_F ||coeff||_F / ||expected|| (B2) | 8,045 |
| recompression roundoff / (eps B2) | 1.23 |
| reference evaluation roundoff / (eps B1), B1 = || |basis| (|coeff| |x|) || | 0.19 |
| stored-factor evaluation roundoff / (eps B3), B3 = || (|x| |U|) |V| || | 0.27 |

Conclusions:
1. The roundoff of this comparison does not scale with `||expected||`. It scales with the operand magnitudes: the cross factors are badly scaled (their norm product exceeds the product's norm by up to 8,045), and the QR/QR/SVD recompression commits an error proportional to `eps ||basis||_F ||coeff||_F`.
2. A defensible allowance is therefore `c eps (B1 + B2 + B3)` with the three terms above: the standard componentwise bound for each of the two matrix-vector evaluations plus the backward error of the recompression. With c = 4 it exceeded the real roundoff by at least 5.8x in every comparison, and it is 0.2x-3.7x the present allowance (consistent with Codex's 3.48x / 4.61x).
3. In practice neither rule is active: the truncation limit dominates by a factor of 5 to 500, and single-coefficient faults of relative size 1e-3, 1e-6 and 1e-9 were rejected in exactly the same number of comparisons under the present rule, the operand rule and the limit alone (24/48, 9/48 with 31-38 of ~113 on other cases, 0/48). Sensitivity to genuine faults is set by the truncation limit, not by the allowance.
4. Recommendation: no change is needed for safety. If the allowance is changed, use the operand form (it stays correct when the tolerance is tightened towards 1e-13, where the present rule could reject valid lists with few rows and badly scaled factors: it needs B2/||expected|| > 57 m). Do not simply multiply the present constant.

### 6.3 Disk read-back in paired assembly

`SpooledOperator.store_tile` copies each array (`tobytes`), hashes it with SHA-256 and writes it; `load` reads it, copies it again, hashes again, and PR #62 then scans the CRC "after partner reload". Spool write + read cost 0.15 + 0.25 s of 14 s at 2,896 unknowns and 1.4 + 2.4-2.7 s of 90 s at 8,588 (3-4 %).
- The read itself cannot be removed without keeping the partner in memory (that is what the spool is for), but with PR #62 the SHA-256 pass and both `tobytes` copies are redundant: the worker CRC covers the interval worker -> disk -> reload. Hashing the buffer in place, or dropping SHA-256, removes roughly 0.2 s per 126 MiB.
- When RAM admission shows both polarizations fit, the existing "memory" pairing already avoids the disk; rotated80 at 2,896 unknowns spools 133 MB although the machine has 15 GiB. Whether to prefer memory pairing under a generous budget is a policy choice; it trades about 3 % time for one operator of resident memory.
- If SHA-256 is dropped, keep the truncation check (short read) and the CRC scan.

## 7. Windows CI (log inspection only, not execution by me)

All ten jobs concluded success on windows-2022 image 20261207.648, CPython 3.13.17, numpy 2.4.6, scipy 1.17.1, psutil 7.2.2 (`ci/`).

| Run | What the logs show was executed on Windows |
|---|---|
| main 49385460503 | 142 tests OK with projection 0 and 1; DLL sha256 dff10d91... |
| PR #61 49386038797 (merge of 5c1a5f0 into 1e208f4) | 148 tests OK x2; DLL sha256 7ed3b90e... equals the manifest; required symbols including `ghost_far_flux_p1` validated; six direct-flux tests ok; **flag never set** (M61-2) |
| PR #62 regression 49386701728 | 152 tests OK x2; nine tile tests and the sheet retry tests ok |
| PR #62 sheet 49386701623 | four jobs (memory/disk x projection 0/1): sheet192 4,375 unknowns VV 5.72e-12 / HH 3.67e-12 (projection 0) and 5.73e-12 / 3.68e-12 (projection 1), disk scratch 72,386,960 bytes; sheet40 5.28e-11 and 4.91e-11 |

The small differences between projection 0 and 1 in the sheet jobs were not investigated further; on Linux the projection setting did not change the fields of the hierarchical rotated80 runs (`rotated80` and `rotated80_proj` rows are identical).

## 8. Limitations and untested configurations

- No Windows or macOS execution. No native-library rebuild; the shipped Linux library was used.
- Polynomial projection and `RetainedOperatorSpool.restore` only at component level; never reached end to end.
- Tile worker processes use `spawn`; my in-memory patches do not reach them, so "worker" faults were injected in the parent after the result returned (four-worker runs) or inline (one worker). Corruption inside a child between compression and its CRC is the before-checksum class.
- PEC case had no low-rank tiles at my size; `_sheet_scaling` was never present at a hook.
- Fault campaign sizes are 1,244-4,104 unknowns; timing up to 8,588 (tiles) and 16,724 (direct flux).
- Timings: 3-4 repetitions, spread about +-5 %; BLAS pinned to one thread in the PR #62 timing harness.
- Energy conservation and mesh-convergence studies were not done; reciprocity was checked on two bistatic cases only.
- No dense reference at 16,640 and 16,724 unknowns (by instruction).
- The airfoil geometry was covered only through the foil2 audit, where no interface is eligible for direct flux.
- Disk pairing of sheets was not exercised by the requested sheet40 command (it falls back to separate assembly on every tree); disk spooling of the TM partner was exercised on dielectric cases instead.
- The three "narrow-gap, slightly worse" configurations Codex mentions were not identified by name; my gap series (2e-2 to 5e-6) and the other eligible cases are reported in L61-3.
- CRC32 is an accident detector (miss probability about 2^-32 per damaged tile), not protection against deliberate tampering.

## 9. Further computational improvements worth pursuing

1. Drop SHA-256 and the `tobytes` copies from the spool now that the CRC exists; merge the two adjacent scans (L62-2). Expected: PR #62's net cost close to zero.
2. Tile size independent of the direct-flux flag (M61-1).
3. Consider extending the direct formula's idea to the regime |k|h > 0.05 only after an error analysis there; the present limit is where the weak form is still accurate, so there is little to gain.
4. At or below roughly 10k unknowns dense LU is faster than the compressed path when memory allows (L61-2); the Automatic profile's choice between them could use measured assembly cost.
5. Parallel CRC scan (6.1), low priority.

## 10. Reproduction

All scripts take the product checkout as an argument and never write into it.

```
# worktrees
git worktree add --detach W/main 1e208f4; git worktree add --detach W/p61 5c1a5f0; git worktree add --detach W/p62 b7e6c47
git worktree add --detach W/comb 1e208f4 && (cd W/comb && git merge --no-edit 5c1a5f0 b7e6c47)

# PR #62: Codex's experiment, main then PR #62
python scripts/tx.py W/main/tools/GHOST geometries/rotated80.geo 1.46 meters compressed out.json env=GHOST_HMATRIX_MIN_UNKNOWNS:0 ref=<dense fields.npz> inj=postfactor,dense,entry,1e-2,0
python scripts/tx.py W/p62/tools/GHOST  ... same arguments ...
# before-checksum class (accepted on both)
... inj=precrc,diag,row,1e-4,0 at=0
# full campaigns: lists in scripts/list_*.txt (paths written as SCRATCH/...), runner scripts/trun.sh LIST PARALLEL OUTDIR, summary scripts/fisum.py
# component projection/spool test
python scripts/tproj.py W/p62/tools/GHOST out.json
# cost
scripts/trun.sh scripts/list_tm.txt 1 OUT ; python scripts/crcbench.py W/p62/tools/GHOST geometries/rotated80.geo 1.46 out.json

# PR #61
python scripts/fx_identity.py out.json ; python scripts/fx_entries.py ... ; python scripts/fx_native.py W/p61/tools/GHOST out.json
scripts/trun.sh scripts/list_r61a.txt 3 OUT ; scripts/trun.sh scripts/list_r61b.txt 3 OUT ; python scripts/r61sum.py OUT
python scripts/bx.py W/p61/tools/GHOST out.json apart520 compressed --direct --reference lu.npz     # wraps the PR's own driver
# allowance trace
python scripts/tallow.py W/p62/tools/GHOST geometries/rotated80.geo 1.46 out.json fault=1e-6
```

Raw data: `raw/` (per-run summaries, tables, timing records), `ci/` (job list and log excerpts), `geometries/`.
