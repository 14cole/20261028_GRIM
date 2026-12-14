# Independent re-review of GHOST 2-D PR #60 (updated head)

Date: 2026-12-14

| Item | Value |
|---|---|
| Repository | 14cole/20261028_GRIM |
| PR | #60, branch `ghost-2d/projection-validation` |
| Reviewed head | `996f16758e0e4d2d854181f3772156dc0de435e3` ("new head") |
| Previously reviewed | `81b8aedf9ceeb01bcf7b6dc1760ce6b3b04c0850` ("old head") |
| Main | `f388d65bb7ab1353f552c73bb6153b7b1608bc7d` |
| Change reviewed | one commit, 11 files, +286 / -47 |
| My host | Linux x86-64, 4 cores, about 15.7 GiB RAM, Python 3.13, NumPy 2.4.6, SciPy 1.17.1 |
| Windows / macOS | not executed by me. Windows evidence is inspection of the hosted job logs only |
| Product code | not modified. All experiments are in-memory patches inside my own harness, in detached scratch worktrees |

All three revisions were checked out as detached worktrees. Nothing was merged, no pull request was opened, and main and the product branch are unchanged.

## 1. Verdicts

| Question | Verdict |
|---|---|
| A. Merge the unconditional integrity improvements | **Yes.** They close every gap I reported (F1 to F5). 448 injected faults in retained blocks: zero accepted wrong results on the new head, against 105 of 201 on the old head. No change to results, counts or memory, cost about 1 % |
| B. Merge the optional projection check (opt-in) | **Yes.** Bit-identical results with it on or off, no false rejections, and it is the only check that catches damage that happens before the checksum is taken |
| C. Enable projection checking by default | **Not in this PR.** The evidence is favourable (section 8), but three items should be done first: Windows sheet-assembly coverage with projection on, an allowance that follows the size of the fit coefficients, and a decision that a false rejection may cost a tiled rebuild |
| D. Is Automatic recovery sufficiently safe | **Yes, with one caveat.** No wrong or partial result in any recovery scenario, retries are bounded, failures are loud, dense LU is preferred. Caveat: the tiled operator that the replay lands on has no checksum of its own (finding R2, same on main) |
| E. Remaining accuracy or efficiency issues that must be fixed before merge | **None.** The two equilibrated exceptions are pre-existing and identical on main. Follow-ups are listed in section 11 |

## 2. Findings, most severe first

No high-severity finding. Nothing here blocks the merge.

| ID | Severity | Finding | Evidence | Recommendation |
|---|---|---|---|---|
| R1 | Medium-low, new | The permutation array `order` (used by every product and by the sampled residual) and the product index `groups` are not part of the integrity baseline. Swapping two entries of `order` after factorization gave an accepted field error of 3.7e-4 in 1 of 4 seeds. The other seeds were stopped only because an inverse rebuild happened to compare trees. Dropping or duplicating a block in `groups` was never accepted wrong, but only because the refinement stalled and triggered a rebuild. Group total: 70 applied, 2 accepted wrong (the same case run twice), 15 stopped, 53 harmless | `tables/fault_summary.txt` group 3b, `raw/fault_injection/L_rot_noff_layout_order_pf_0.json` | Add a CRC32 of `order` and `position`, and the identity of the rows in each product group, to `_block_layout`. Cost is microseconds. The array is 8 bytes per unknown, so exposure is roughly 1e-4 of that of the blocks |
| R2 | Medium for question D, pre-existing | The tiled operator (used below 1,024 unknowns, after a hierarchical rejection, and as the target of the integrity replay) has no checksum. A change to one dense tile before a solve batch was accepted with a field error of 2.7e-5 to 3.9e-5 in 4 of 4 runs on the new head and on main | `tables/fault_summary.txt` group 6, `raw/fault_injection/K_*` | Not a regression. State it in NUMERICAL_METHODS.md next to the CRC paragraph, and consider the same worker-to-release checksum for tiles in a later PR |
| R3 | By design | Damage that happens before the block checksum is taken (inside recompression) is invisible to CRC32. With projection off, 6 of 8 such faults were accepted (up to 9.4e-4). With projection on, 8 of 8 were caught and rebuilt | group 1 | This is the case for the opt-in check (B) and for eventually enabling it by default (C) |
| R4 | Low | When the Automatic replay itself fails, the exception the caller sees is the replay's (MemoryError or a rank rejection). The original integrity failure appears only in a warning | 16 runs in `tables/automatic_recovery.txt` | Chain the original error (`raise ... from`) or name it in the final message |
| R5 | Low | Windows: the sheet-assembly workflow has no projection setting, so paired memory and disk assembly have not run on Windows with projection on. The only dense-reference audit with projection on is foil2 | `ci/windows_job_excerpts.txt` | Add `projection: ['0','1']` to the sheet workflow before considering C |
| R6 | Low | Operator evidence still carries `far_factor_integrity='crc32_before_factorization'` next to the new `block_integrity` key | `hmatrix.py` line 1361 | Remove the stale key or document that it is kept for compatibility |
| R7 | Low, efficiency | The integrity scans are serial. At 29,974 unknowns each scan is 0.24 s for about 690 MiB (2.8 GiB/s), six scans per request. In disk mode the TM scan during assembly reads 620 spooled blocks back from disk (0.95 s) | `tables/timing.txt` | Optional: run the scan on the existing thread team (zlib releases the interpreter lock). Optional: skip the read-back for spooled blocks, since SHA-256 at reload plus CRC32 before factorization already cover them |
| R8 | Info | The sampled-row diagnostic uses a random sample per run, so the flagged counts vary between runs (coating: 21/64 and 29/64 for the same operator. bodies600: Codex 56/128, mine 61/128) | `tables/coating_and_codex.txt` | Fine for a diagnostic. Say so in the documentation |
| R9 | Info, pre-existing | Standard-mode accuracy exceptions are unchanged from main (section 7). Three of my new geometries differ from dense LU by 1.5e-10 to 3.7e-10 at condition numbers 1.7e5 to 5.6e5, with backward errors of 3e-13 | `tables/new_geometries.txt` | No action in this PR |

## 3. Method

1. Read the complete product diff between the old and new heads, and the new tests.
2. Unit tests on the new head, projection off and on (executed by me, Linux).
3. Windows runs 49317536310 and 49317536291: run and job metadata and the four job logs, read through the REST API. Artifacts could not be downloaded (storage host not reachable from my environment).
4. Fault injection with my own harness (`scripts/hx.py`), one fresh process per run, against the old head (projection on) and the new head (projection off and on). Every run records whether the injection was actually applied. Results are compared with a dense LU reference computed separately. A result is "accepted wrong" if the run returns fields that differ from dense LU by more than 1e-9.
5. Regression: 95 configurations from my first review plus 21 new warped geometries, comparing main, old head and new head (projection off and on) bit for bit, with dense-reference audits.
6. Codex's eight commands with projection disabled and enabled, and the exact distorted-coating recipe.
7. Timed runs at 15,026 to 30,242 unknowns, one process at a time on an otherwise idle machine, two repetitions in alternating order.

## 4. Unit tests and Windows evidence

| Platform | Projection | Result | How verified |
|---|---|---|---|
| Linux (my host), new head | off | 139 tests OK, 171 s | executed |
| Linux (my host), new head | on | 139 tests OK, 181 s | executed |
| Windows Server 2022 hosted runner, job "windows (0)" | off | 139 tests OK, 205 s | log inspection |
| Windows Server 2022 hosted runner, job "windows (1)" | on | 139 tests OK, 214 s | log inspection |

What the Windows logs show:

- Both runs have `head_sha` 996f167 and tested the merge commit `a7c0b86` (996f167 merged into f388d65).
- Image windows-2022 20261207.389.1, CPython 3.13.17, numpy 2.4.6, scipy 1.17.1, psutil 7.2.2, BLAS threads set to 1.
- `GHOST_HMATRIX_PROJECTION_CHECK` is 0 in one job and 1 in the other, in every step.
- `ghost_far.dll` was loaded, its SHA-256 (`dff10d91...f8a241`) was compared with the manifest, and its symbols were validated.
- All eight new integrity tests are listed as `ok` in both jobs.
- foil2 audit, identical with projection 0 and 1: peak error VV 8.60e-13, HH 5.53e-13 (Linux: 9.18e-13, 5.33e-13), equilibrated at most 1.50e-13.
- Sheet workflow (memory and disk jobs): sheet192 peak errors 5.7e-12 and 3.7e-12, `sheet_pair` as requested, scratch bytes 72,386,960 for disk and 0 for memory. sheet40 fell back to separate assembly with the expected rejection message, peak error 4.9e-11 and 5.3e-11. This workflow sets no projection variable (R5).

## 5. Fault injection

### 5.1 Totals

| Group | Old head, accepted wrong / applied | New head, accepted wrong / applied | New head outcome |
|---|---|---|---|
| Retained blocks, all windows from worker checksum to release (2a to 2d) | 105 / 186 | **0 / 423** | 289 stopped by `OperatorIntegrityError`, 117 rebuilt or replayed accurately, 17 stopped by the replay's own error |
| Block order, membership, column indices, offsets, placement (3a) | 0 / 15 | **0 / 25** | 25 stopped by the integrity error |
| Before the checksum exists, inside recompression (1) | 0 / 8 (projection on) | 6 / 8 projection off, **0 / 8 projection on** | R3 |
| Product index and permutation, outside the checksum (3b) | 0 / 12 | 2 / 70 (one distinct case, run twice) | R1 |
| Inverse only (4) | not run | **0 / 88** | 65 harmless, 23 stopped loudly |
| After the release check (5) | not run | 0 / 6 | harmless by construction |
| Tiled operator (6) | 1 / 2 on main | 4 / 8 | R2, pre-existing |

Worst field error of any recovered result: 5.2e-11 (the normal compressed-versus-dense level for that sheet case). Worst accepted error on the old head: 5.7e-2.

### 5.2 By window (new head, projection off unless stated)

| Window | Applied | Accepted wrong | Notes |
|---|---|---|---|
| 2a worker checksum to storage (`blockrow`, `store`) | 65 (+22 projection on) | 0 | caught at the scan during assembly, then rebuilt separately or with tiles. Old head: 11 of 31 accepted |
| 2b storage to factorization (`index`, `validate`, after assembly) | 66 (+44) | 0 | near blocks and dense far lists are now covered. Old head: 20 of 70 accepted |
| 2c after factorization, before the solve | 98 (+20) | 0 | includes optional inverse upgrades. Old head: 39 of 47 accepted |
| 2d between solve batches, during products, after the last residual | 108 | 0 | Old head: 35 of 38 accepted |

Specific points Codex asked about:

- **F1, optional upgrade and recovery handlers.** No run on the new head returned a result after an integrity error. On the old head 11 runs raised a rejection and still returned a wrong result. On the new head that count is 0.
- **F2 and F3, all three storage types.** Low-rank far factors, dense far lists (case rt_core, 10 of 10 stopped or rebuilt. Old head 10 of 10 accepted) and dense near blocks (old head accepted up to 5.7e-2). Bit flips, NaN, whole-list scaling by 1e-6, and single-coefficient changes down to 1e-9 of the list RMS are all detected. Detection does not depend on magnitude.
- **F4, release.** Damage injected after the last residual calculation of a solve is caught by the release check in every buffered run and every streaming bistatic run. Damage between batches is caught before any field of the damaged batch is released. In streaming mode, earlier batches that were already delivered had been verified. Second-frequency damage was stopped in every run. Standalone factor solves check on every return (code inspection plus Codex's test).
- **Corruption after the last check** cannot change the solution that was already computed. I confirmed 6 of 6 harmless.
- **Inverse only (priority 3).** 88 runs on three geometries: single entries up to 1e4 times the RMS, scaling, zeroing, NaN and noise in leaf LU factors and in the low-rank coupling factors. 65 runs returned results at the clean accuracy level (worst 4.5e-11, identical to the undamaged run) at the cost of extra refinement or one rebuild. 23 stopped loudly (non-finite values or non-convergence). None was accepted wrong. The inverse is only a preconditioner. Accuracy is decided by the residual against the checksummed operator, so inverse damage is an availability and runtime matter, not an accuracy matter.

### 5.3 Disk-spooled TM coefficients (priority 4)

Case bridge60 with disk pairing, explicit compression and Automatic (`tables/spool.txt`).

| Fault | Outcome |
|---|---|
| Block changed between the worker checksum and the scratch write (SHA-256 then covers the damaged bytes) | CRC32 mismatch during assembly, both polarizations rebuilt separately, accurate |
| Byte flipped in the scratch file after writing | SHA-256 mismatch at reload, TM rebuilt separately, accurate |
| File truncated | detected at reload, TM rebuilt, accurate |
| Reloaded far or near block changed after its SHA-256 passed | CRC32 mismatch before factorization (old head: the near-block case was accepted with a field error of 5.5e-5). Explicit compression stops. Automatic replays, and for this geometry the tiled replay is rejected (rank above 256), so the run stops with that error |
| Sample values changed before the write or after reload | no wrong result (not covered by a checksum, they only feed the checks) |
| Reload refused for memory, write failure, no space, cancellation during writing | rebuilt separately or cancelled cleanly |

No scratch file was left behind in any run.

## 6. Automatic recovery (F5)

About 50 applied scenarios, forcing compression with a 0.62 GiB budget, global mesh and one assembly worker (`tables/automatic_recovery.txt`). Selection of compression and application of the injection were confirmed in every counted run.

| Scenario | Result |
|---|---|
| Damage at any window (30 recovered runs: 25 rotated80, 1 two-frequency, 4 sheet bridge) | request replayed or rebuilt once, field error 5.0e-13 (rotated80), 3.2e-11 (two-frequency), 5.2e-11 (bridge), warning issued, `failed_attempts` records the integrity error for post-assembly faults |
| Same faults on the old head (3 runs) | accepted wrong (up to 9.2e-4) |
| Dense retry priority, 10,941 unknowns, 8 GiB (2 runs) | selected `dense` after the compressed attempt failed. No tile replay. Result equals dense |
| Second failure inside the replay: integrity error, MemoryError, rejection | each stops with that error. One replay only, no loop |
| Cancellation inside the replay | `KeyboardInterrupt` propagates |
| Tile admission at 0.30 and 0.40 GiB, and the sheet case at 0.30 GiB (8 runs) | replay refused by memory admission, run stops with MemoryError |
| Second-frequency failure | whole request replayed. With 0.62 GiB the two-frequency replay is refused (needs 0.628 GiB) and the run stops |
| Paired memory and disk, fault during assembly | joint assembly rejected, TE and TM rebuilt independently, accurate (5.2e-11) |
| Paired memory and disk, fault after factorization | replay attempted, tiles rejected for this geometry (rank above 256), run stops |
| Explicit compressed, fault after assembly | stops with `OperatorIntegrityError` |
| Explicit compressed, fault during assembly | the existing rejection path rebuilds with tiles, accurate. This is documented behaviour |

The retry loop is bounded by construction: a replay entry is appended only for an attempt whose `tile_reason` is empty, and the replay itself carries a reason. No damaged operator is reused, because the request function is called again with a new assembly session. No partial result escapes, because an integrity error leaves the function by exception.

## 7. Accuracy and regression

### 7.1 Regression against main and the old head

| Set | Configurations | Fields bit-identical (main = old = new off = new on) | Counts, ranks, storage identical |
|---|---|---|---|
| First-review matrix (PEC, dielectric, magnetic, coated, sheets, sheet with PEC, sheet with dielectric, nested, degrees 1 to 3, all experiment modes, pairing modes, bistatic) | 95 | 95 | 95 |
| New warped geometries (PEC, IBC, dielectric, magnetic, PEC-backed and IBC-backed coating, two dielectrics, impedance sheet, sheet bridge, nested, degrees 2 and 3, weighted, pairing) | 21 | 21 | 21 (operator byte count +8 bytes per sample row, see below) |
| Large scenes in the timed runs | 6 | 6 | 6 |

The only metadata difference is `operator_bytes`, larger by 1,024 or 2,048 bytes, which is the reservation for the new per-row diagnostic (40 instead of 32 bytes per sampled row).

The new geometries are quadratic warps plus rotation of the shipped material examples and of three of my earlier scenes (`scripts/mkwarp.py`, files in `geo/`). One case (thin dielectric at 10 GHz) is outside the thin-layer validity range and is rejected with a clear error on all revisions.

### 7.2 Codex's commands, new head, projection off and on

All eight reproduce Codex's numbers, and each is identical with projection off and on.

| Command | Unknowns | Peak field error | Equilibrated | Codex |
|---|---|---|---|---|
| foil2 audit | 4,162 | 9.18e-13 | 1.50e-13 | 9.18e-13 |
| kite3 audit | 2,322 | 5.29e-13 | 5.3e-14 | 5.29e-13 |
| rotated80 weighted | 2,896 | 4.61e-12 | 2.1e-14 | 4.61e-12 |
| sheet40 degree 3 disk | 4,711 | 5.55e-11 | 2.9e-14 | 5.55e-11 |
| slabs4 both | 5,276 | 9.04e-11 | 5.7e-14 | 9.04e-11 |
| trap2 | 4,026 | 1.37e-12 | 8.0e-14 | 1.37e-12 |
| bodies600 weighted | 4,348 | 2.46e-12 | 3.68e-14 | 2.46e-12, 3.68e-14 |
| bodies600 standard | 4,348 | 1.52e-11 | **1.538e-12** | 1.52e-11, 1.538e-12 |

### 7.3 The two equilibrated exceptions

| Case | Main | Old head | New head | Weighted mode |
|---|---|---|---|---|
| bodies600 standard, equilibrated | 1.538e-12 | 1.538e-12 | 1.538e-12 | 3.68e-14 |
| Distorted coating degree 3 (1,866 unknowns), equilibrated | 3.828e-12 | 3.828e-12 | 3.828e-12 | 4.53e-13 |
| Distorted coating, field / physical | 9.463e-12 / 1.146e-13 | same | same | 3.63e-12 / 1.34e-13 |

The coating recipe was reproduced exactly: 1,866 unknowns, and all three of Codex's numbers.

Cause, as in my first review: standard mode compresses to a tolerance relative to the whole operator, so rows that are small in absolute terms carry a larger relative error. Measured over all rows against the dense matrix:

- bodies600 standard: 2,016 and 2,113 of 4,348 rows are above 1e-11 relative to their own norm (worst 2.5e-10). Weighted: 0 of 4,348 (worst 2.9e-12).
- Coating standard: 181 and 873 of 1,866 rows above 1e-11 (worst 3.4e-10). Weighted: 0 and 74 (worst 3.1e-11). Tolerance 1e-13 as a diagnostic: equilibrated 2.3e-13.

Merge concern: none. Both are identical on main, the fields agree with dense LU to 1e-11, and the new diagnostic reports them correctly. They are an argument for the weighted mode, which is outside this PR.

### 7.4 F9 diagnostics

Checked against my own all-row comparison with the dense matrix on 38 operators (19 new geometries) plus bodies600 and the coating:

- Indexing is by original row number. Reported values equal my recomputed values at the same rows to within 2.4e-14 absolute.
- The flagged counts equal my counts at the sampled rows in every case (for example bodies600: 31 and 30 reported, 31 and 30 recomputed).
- The dropped-tail allowance is included in the numerator, as documented.
- Zero rows: none occurred. By inspection the denominator floor of 1e-300 gives 0 for an exact zero row and a very large finite value otherwise.
- Serialization: the map serializes to JSON (integer keys become strings).
- Acceptance is unchanged: fields and counts are bit-identical to the old head in all 122 configurations.
- 64 rows are reported per operator. The sample is random per run (R8).

## 8. Projection allowance (priority 6)

- New head, projection on: 454 comparisons on six cases, largest difference 0.15 of the bound. First review: 11,586 comparisons, largest 0.21. No false rejection in any run of either review, nor in the 139 unit tests on Linux and Windows.
- The roundoff term was at most 26 % of the truncation term in these runs, so at the shipped tolerance the bound is governed by truncation.
- Still open from the first review: a synthetic skeleton with coefficient growth of 1e4 or more is rejected falsely, because the roundoff term scales with the size of the expected block and not with the size of the fit coefficients.

Recommendation: leave the allowance as it is for the opt-in. Before default-on, scale the roundoff term with the fit coefficient norms, and collect margins on Windows for sheet cases. A false rejection costs time and memory (tiled rebuild), not accuracy.

## 9. Performance

Scenes from `benchmark_twod_sheet_scale.py` geometry at 4.342857 GHz, degree 1, 12 incidence angles, both polarizations. Wall seconds, two repetitions in alternating order (old first, then new first).

| Unknowns, threads, pairing | Old head, projection on | New head, projection on | New head, projection off | Peak RSS MiB old / new on / new off |
|---|---|---|---|---|
| 15,026, 1, separate | 103.6, 110.7 | 105.4, 106.6 | 103.0, 110.1 | 759 / 759 / 762 |
| 15,026, 4, separate | 57.9, 65.7 | 59.0, 63.0 | 60.0, 64.5 | 983 / 967 / 917 |
| 21,819, 4, separate | 109.8, 127.2 | 117.2, 121.1 | 122.9, 118.5 | 1,117 / 1,103 / 1,093 |
| 29,974, 4, separate | 143.6, 147.8 | 145.9, 155.3 | 147.5, 169.5 | 1,605 / 1,598 / 1,600 |
| 29,974, 4, disk | 121.0, 107.0 | 121.8, 106.3 | 128.1, 110.0 | 1,731 / 1,724 / 1,748 |
| 30,242, 4, disk, projection off | old off 115.3, 114.3 | | 115.2, 113.0 | 1,735 / - / 1,772 |

- Fields are bit-identical across all timed runs of each scene, and counts, ranks and storage match.
- Differences between heads are inside the run-to-run spread (up to 15 % between repetitions on this shared host). My absolute times are 15 to 25 % slower than in the first review on the same machine, so only comparisons within this session are meaningful.
- Direct measurement of the integrity work at 29,974 unknowns: six scans of about 690 MiB each, 0.24 s per scan, 1.41 s in total, plus 0.44 to 0.61 s of checksum time inside the assembly workers. That is about 1.4 % of a 145 s solve on four threads and 0.7 % of a 256 s solve on one thread.
- Disk pairing: 2.2 s in scans (the TM scan during assembly reads 620 spooled blocks back, 0.95 s) plus 0.68 s in workers, about 2.6 % of 111 s.
- Transient memory: no block needed a contiguous copy (0 non-contiguous arrays in every scan). Spooled blocks are read one at a time, the largest 8.4 MiB. Peak RSS is unchanged within 2 %.

This agrees with Codex's table (differences of -0.1 to +3.4 s).

## 10. What was not checked

- No execution on Windows or macOS. Windows statements come from logs of the hosted runs.
- Faults are software injections into Python objects. No hardware fault model, and no faults in native assembly code while it runs.
- CRC32 can collide (about 2e-10 per damaged block). Not tested.
- Not attacked: the coefficient oracle, right-hand sides, far-field projection, mesh data, the dense LU path, row and column scaling vectors.
- Problems above 30,242 unknowns, GPU paths, and several requests in one process were not run.
- Automatic recovery was exercised on four geometries. Sheet geometries whose tiles exceed rank 256 cannot be replayed and stop.
- Seeds per cell are few (1 to 4). The totals are counts, not probabilities.
- Timing has two repetitions per cell on a shared virtual machine.

## 11. Recommendations

Before or with the merge (small):

1. R1: include `order`, `position` and the product-group membership in the integrity baseline.
2. R6: remove or document the stale `far_factor_integrity` key.
3. R2: one sentence in NUMERICAL_METHODS.md that tiled operators are not covered.

After the merge:

4. R4: chain the original integrity error when the replay fails.
5. R5: add the projection matrix to the Windows sheet workflow.
6. R2: worker-to-release checksums for tiles.
7. R7: thread the scans. Skip the read-back of spooled blocks during assembly.
8. C: coefficient-aware roundoff allowance, then reconsider default-on.
9. Outside this PR: the weighted mode removes both equilibrated exceptions.

## 12. Reproduce

From `scripts/`, with `R` a scratch directory containing detached worktrees `t/main`, `t/old`, `t/new`, the geometries in `geo/`, and `SCRATCH` in the scripts and lists replaced by that directory:

```
./ut.sh                                   # unit tests, projection 0 and 1
python3 figen2.py $R A > listA.txt        # campaigns A B C D E F G (other lists are in raw/lists)
./firun.sh listA.txt 3                    # one process per injection
python3 fisum2.py $R/out/fi A,B,C,D,E,F,G,H,J,K,L by=stage csv=fault_all.csv
./run.sh qspool.txt 2 $R/out/spool        # disk spool faults
./q60b.sh off; ./q60b.sh on               # 95-configuration regression on the new head
python3 reg12.py $R/out/reg OLD_REG_DIR   # compare with main and old-head fields of the first review
./run.sh qnew.txt 1 $R/out/new; python3 newsum.py $R/out/new
./run.sh qcoat.txt 1 $R/out/coat          # exact distorted coating
./codex12.sh                              # Codex's eight commands, projection 0 and 1
./time12.sh; python3 ttab12.py $R/out/time
```

Single injection example:

```
python hx.py $R/t/new/tools/GHOST $R/geo/rotated80.geo 1.46 meters compressed out.json \
  ref=ref_rotated80.npz inj=relerr,entry,1e-2,0 batch=24 injat=1
```

## 13. Files

| Path | Content |
|---|---|
| `scripts/` | harness and drivers |
| `geo/` | new warped geometries |
| `raw/fault_injection/` | one JSON per injection run (935 files) |
| `raw/spool/`, `raw/regression/`, `raw/new_geometries/`, `raw/coating/`, `raw/codex_commands/`, `raw/timing/`, `raw/diagnostics/` | raw results |
| `raw/lists/` | exact command lists |
| `raw/unit_tests_new_projection_*.log` | unit test logs |
| `tables/` | summaries used in this report |
| `ci/` | run and job metadata and log excerpts of the two Windows runs |
