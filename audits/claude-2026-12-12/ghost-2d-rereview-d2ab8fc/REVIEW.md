# Independent re-review — GHOST 2D `ghost-2d/accuracy-and-efficiency` @ `d2ab8fc`

| | |
|---|---|
| Baseline | `main` @ `6a1e8a5` |
| Reviewed head | `d2ab8fc5330676b5272185fe28cd26c13018df5b` (12 commits; the five new ones `c458dca`, `054aece`, `3aa8200`, `c7c497a`, `d2ab8fc` verified) |
| Previous review | `audits/claude-2026-12-12/ghost-2d-accuracy-efficiency-review/REVIEW.md` (head `1431a4d`) |
| Comparison revisions | `main`, `0c06a4a` (before sample reuse), `1431a4d` (previous head), `d2ab8fc` (new head) |
| Host | Linux x86-64, 4 cores, ~15 GiB, Python 3.13, NumPy 2.4.6, SciPy 1.17.1. Timing noise on this host is about ±10 % run to run. |
| Windows | Not run by me. I verified the GitHub Actions run through the API and its log, and rebuilt the DLL myself on Linux. |
| Product code modified | None. |

## 1. Decision

**APPROVE WITH CONDITIONS — one merge blocker.**

All four earlier follow-ups are addressed and the corrections hold up (details in section 2). The new head is
correct: dense results are now bit-for-bit equal to main for first-order cases, compressed results agree with
dense to ~1e-12, and results are bit-identical across random validation draws and thread counts.

The blocker is new and was exposed only by going above 20,000 unknowns, which the first review did not reach:

* **N1 (High).** The wider block-admission setting introduced earlier on the branch (`ETA` 1.0 → 2.25,
  commit `1f49cc8`) makes large compressed problems slower and much heavier than main. At 21,514 unknowns
  the head needs 629–699 s and 3.9 GiB; main needs 596 s and 2.9 GiB; the head with `ETA = 1.0` forced needs
  **451 s and 2.9 GiB**. The setting helps only below ~10k unknowns (7–11 % less peak memory, no time gain).

Fix N1 (simplest: `ETA = 1.0`; better: make the wide admission conditional on list size) and re-measure at
≥20k unknowns. Everything else can be deferred.

## 2. Disposition of earlier findings

| ID | Was | Now | Status |
|---|---|---|---|
| F1 | High | Low | Memory regression fixed; time back to within noise of `0c06a4a`. Keeping sample reuse is **not justified by evidence** (no measurable gain) but no longer harmful. |
| F2 | High | Medium | Real improvement for faults spanning ≥ ~30 rows (always caught). Faults in a few rows still pass most of the time. The checksum does not address construction errors. |
| F3 | Medium | Resolved (Low residue) | DLL rebuilt byte-identical twice by me; Windows CI run is genuine and green. CI trigger scope is too narrow. |
| F4 | Medium | Resolved | Masks removed; dense results now bit-identical to main; no speed loss. |
| F5 | Medium | Medium (unchanged) | Compressed mixed sheet + PEC still differs from dense by 8.4e-5. Deferred. |
| F6 | Low | Low — **not a blocker** | See section 4. |
| F7 | Low | Low (unchanged) | Export text/metadata change; document. |
| F8 | Low | Low (unchanged) | No gate for faceting error. |

### F1 — sample reuse (`054aece` on top of `1431a4d`)

Kite PEC, P1, compressed, 1 thread, isolated processes, three rounds in different orders:

| Unknowns | Revision | Runs | Total s median (min–max) | Peak MiB | Kernel s | Build s |
|---|---|---|---|---|---|---|
| 15,322 | main | 3 | 267 (246–271) | 1694 | 158 | 216 |
| 15,322 | `0c06a4a` | 3 | 202 (193–252) | 1647 | 95 | 160 |
| 15,322 | `1431a4d` | 3 | 277 (276–284) | 2435 | 108 | 234 |
| 15,322 | head | 3 | 216 (209–231) | 1649 | 105 | 175 |
| 7,886 | main | 2 | 80 | 683 | 54 | 68 |
| 7,886 | `0c06a4a` | 2 | 58 | 634 | 33 | 47 |
| 7,886 | `1431a4d` | 2 | 59 | 639 | 33 | 48 |
| 7,886 | head | 2 | 61 | 634 | 35 | 50 |

Codex's numbers (170 / 222 / 175 s; 1643 / 2404 / 1643 MiB) are confirmed in direction and size. Peak memory
is fully restored. A noise-free counter settles the reuse question: coefficient evaluations at 15k are
63.4 M (`0c06a4a`), 68.7 M (`1431a4d`), 64.0 M (head). The head's count includes ~2.0 M for the new validation
pass, so reuse saves at most ~1.4 M (2 %). Head is 5–7 % slower than `0c06a4a` at both sizes, inside host noise.
**Conclusion:** reuse adds ~80 lines to `cross_approximation` (`compressed/hmatrix.py` 475–668) for no measurable
return; reverting that function to `0c06a4a` is the simpler choice. Deferrable.

### F2 — randomized validation and checksum (`3aa8200`)

What changed (`compressed/hmatrix.py`): calibration rows stay deterministic (leaf-middle); after compression a
fresh draw of one random row per leaf (`_validation_rows`, line 939; seed from `secrets`, recorded) replaces them
and is validated (lines 913–917); the same rows then check every solve. A CRC32 of the low-rank factors is taken
after validation (line 923) and re-checked before factorisation (`hmatrix_factor.py` line 230).

Construction-time fault injection (`scripts/inject2.py` corrupts rows of the largest far block *before* the
solver's own validation; kite PEC, 2,322 unknowns, 291-row block, rows scaled by 1+ε):

| Corrupted rows | ε | Trials | Rejected (correct answer via fallback) | Passed through | Field error when passed |
|---|---|---|---|---|---|
| all 291 / all but calibration rows / 128 contiguous | 0.1, 1e-3, 1e-6, 1e-9 | 12 | 12 | 0 | — |
| 64 random | 0.1 | 8 | 8 | 0 | — |
| 32 random | 0.1 | 8 | 8 | 0 | — |
| 8 random | 0.1 | 8 | 4 | 4 | 0.44–0.57 % |
| 1 random | 0.1 | 7 | 1 | 6 | 0.09–0.11 % |

My original post-assembly injection is now stopped by the checksum (3 of 3), with a hard error rather than a
fallback.

Assessment:

* The random draw is a genuine improvement: the block-wide fault that produced a 6.7 % error in the first
  review is now always caught, at every amplitude down to 1e-9.
* It remains a spot check. About 5 % of rows are seen at 2.3k unknowns and 0.8–1.2 % at 15–21k, so a fault
  confined to a handful of rows passes with probability ≈ (1 − s/N)^k. The diagnostics now say so
  (`uniform_single_row_miss_probability`), which is honest.
* **The checksum does not detect compression errors.** It only detects a change between validation and
  factorisation (memory corruption, or my earlier test method). All three new "fault-injection" tests in
  `tests/test_twod_compression.py` exercise this path or the row selection; none injects a fault before
  validation. Add one (patch `secrets.randbits`, corrupt a block inside `_assemble`, expect rejection).
* Reproducibility: three repeats with different seeds and a 3-thread run give **bit-identical fields**; only the
  reported sampled errors differ. The seed is recorded and the rows are replayable. Risk: an operator close to
  `OPERATOR_ERROR_LIMIT` (1e-11) could be accepted on one draw and rejected on the next. Observed validation row
  errors at 15–21k are 1.9e-12–2.7e-12 (margin ~4×), so this is not occurring, but an environment variable to
  pin the seed would make any such case reproducible.
* Cost: one extra row-query pass (2.0 M of 64 M coefficients at 15k, 3 %); validation stage 0.3–2.4 s; CRC
  negligible.

### F3 — Windows DLL (`c7c497a`, `d2ab8fc`)

* `python build.py --reproduce-windows-far` with `ziglang==0.13.0` on this Linux host, twice: both outputs have
  SHA-256 `dff10d91…f8a241`, identical to the shipped `ghost_far.dll` and the manifest. The recipe patches only
  the four-byte COFF timestamp, as documented.
* Actions run 48965028581: event `push`, head `d2ab8fc`, runner `windows-2022`, conclusion success. Log shows the
  DLL hash assertion and load, `Ran 56 tests … OK`, and the foil2 audit (4,162 unknowns, backward error ≤2.2e-13).
* Residue (Low): the workflow triggers only on pushes to this branch (`.github/workflows/ghost-2d-windows.yml`
  lines 3–7), so it will never run on `main` or on pull requests after the merge; it does not rebuild the DLL;
  there is no non-AVX machine. Change the trigger to `main` + `pull_request` when merging.

### F4 — separation masks removed (`c458dca`)

Dense head vs dense main is exactly 0 difference on 14 first-order cases (the remaining cases differ by ≤3e-15
from the previous head). Dense 7,886-unknown run: 83 s (head) vs 83 s (`0c06a4a`) vs 103 s (main). Confirmed:
simpler, same accuracy, no speed loss.

## 3. New findings

### N1 — High — wide block admission regresses large problems (merge blocker)

*Where:* `compressed/hmatrix.py` line 45 (`ETA = 2.25`), consumed as a default argument at lines 1023 and 1114;
introduced by `1f49cc8`.

*Evidence* (kite PEC, P1, compressed, 1 thread):

| Unknowns | Configuration | Total s | Peak MiB | Kernel s | Build s | Max rank | Coefficients |
|---|---|---|---|---|---|---|---|
| 21,514 | main | 596 | 2869 | 316 | 500 | 184 | 127 M |
| 21,514 | `0c06a4a` | 613 | 3883 | 213 | 520 | 329 | 147 M |
| 21,514 | head (2 runs) | 629, 699 | 3915, 3928 | 237 | 571 | 330 | 147 M |
| 21,514 | head, `ETA` forced 1.5 | 639 | 4077 | 215 | 573 | 330 | 154 M |
| 21,514 | **head, `ETA` forced 1.0** | **451** | **2865** | 202 | 380 | 185 | 129 M |
| 15,322 | head | 216 (209–231) | 1649 | 105 | 175 | 170 | 64 M |
| 15,322 | head, `ETA` forced 1.0 | 178 | 1704 | 93 | 145 | 138 | 63 M |
| 7,886 | head / forced 1.0 | 54–55 / 53 | 667–670 / 715 | 33 | 45–47 / 44 | 97 / 80 | 20 M / 21 M |
| 9,133 (coated) | head / forced 1.0 | 42 / 41 | 669 / 751 | 20 | 34 / 33 | 39 / 33 | 19 M / 21 M |

The wide setting buys 7–11 % peak memory below ~10k unknowns and nothing in time; at 15k it costs ~20 % time;
at 21.5k it costs 40–55 % time and 37 % peak memory and loses to main on both. Retained storage is the same
(~1.6 GiB at 21.5k), so the extra gigabyte is transient workspace for high-rank (330) wide lists. Fields agree to
3e-12 in all configurations. (In the first review I reported that forcing `ETA` changed nothing; that override
did not take effect because the value is bound as a default argument — corrected here with
`scripts/etatest.py`, which reports the value actually used.)

*Action:* set `ETA` back to 1.0, or admit the moderately separated pairs only for lists below a size/rank cap,
and add a ≥20k-unknown case to the benchmark driver. With `ETA = 1.0` the branch is 1.32× faster than main at
21.5k with equal memory.

### N2 — Low — Windows CI trigger scope (see F3).

### N3 — Low — two rejection paths behave differently

Validation rejection falls back silently to another backend and returns a correct answer (backend reported as
`cpu_compressed`); checksum rejection aborts the run with `HMatrixRejected … Dense override`. Both are defensible,
but the fallback target for a very large problem was not tested for memory safety.

## 4. F6 — accepted solve slightly above the stated limit

Coated circle, 4,320 unknowns, condition 6.6e4, six repeats on the head: full-row backward error 1.0048e-12
every time (limit 1e-12), field error 1.8e-10–2.4e-10, always accepted. The sampled value the solver sees is
1.2e-13 — **eight times smaller than the full-row maximum**. For the other audited cases the ratio is 1–3.

* **Should it block the merge? No.** The forward error is bounded by condition × backward error ≈ 6.6e4 × 1e-12
  = 7e-8 and measured at 2.4e-10, about 2e-9 dB. The 1e-10 "field threshold" is the benchmark script's own
  number, not a product criterion.
* **Automatic safety margin / tighter rebuild? Not recommended.** To catch this case from the sampled value the
  trigger would have to sit near 1e-13, where ordinary cases live (0.4e-13–2.9e-13 in 19 cases), so most solves
  would rebuild at twice the assembly cost for no practical accuracy gain.
* **Do the criteria bound field error?** They bound sampled backward error. With the condition gate at 1e6 the
  worst-case field error is ~1e-6 × (sampled-to-full factor ≤ ~10), i.e. ≤1e-5 — adequate for RCS work, but it
  should be stated that way.
* **Cheap correction:** document the limit as a sampled quantity, and report `condition × sampled backward error`
  as the forward-error indicator in the diagnostics. Offer the 1e-13 tolerance as an opt-in for users who need
  1e-11 field agreement.

## 5. Whole branch against main (head `d2ab8fc`)

| Case | Unknowns | Method | Main s | Head s | Speed-up | Main peak MiB | Head peak MiB |
|---|---|---|---|---|---|---|---|
| Airfoil 2.7 GHz | 7,850 | compressed | 43 | 36 | 1.19× | 599 | 545 |
| Kite 12 GHz | 7,886 | compressed | 80 | 61 | 1.31× | 683 | 634 |
| Kite 12 GHz | 7,886 | dense | 103 | 83 | 1.24× | 3050 | 3048 |
| Kite 12 GHz, 4 threads | 7,886 | compressed | 40 | 32 | 1.25× | 900 | 856 |
| Coated egg 3 GHz | 9,133 | compressed | 55 | 45 | 1.22× | 711 | 630 |
| Kite 24 GHz | 15,322 | compressed | 267 | 216 | 1.24× | 1694 | 1649 |
| **Kite 34 GHz** | **21,514** | **compressed** | **596** | **664** | **0.90×** | **2869** | **3922** |

(First-review results for smaller cases, P2/P3 and mixed sheet + PEC still apply: 1.2–1.3× at P1, no change at
P2/P3, 2× for mixed sheet + PEC dense.)

Accuracy on the head: 19 dense/compressed pairs agree to 4e-15–1.9e-12 (2e-10 and 1e-9 for the two cases that fail
the condition gate on both branches; 8.4e-5 for F5); 16 full-row audits 8e-14–1.0e-12; 56 tests pass; analytic
cylinder agreement carries over because head dense equals main dense exactly.

Memory forecast (7,886 unknowns): compressed forecast peak 1005 MiB vs 666 measured (conservative); dense 3247 vs
3071 (6 % high). Not checked at 21.5k, where N1 adds a gigabyte of transient workspace.

## 6. Merge blockers vs future work

**Before merge**

1. N1 — restore `ETA = 1.0` or make wide admission size-limited; re-measure at ≥20k unknowns.

**Worthwhile afterwards**

2. F2 — add a pre-validation fault-injection test; consider 2–4 random rows per leaf (each extra row per leaf
   costs ~3 % more coefficient evaluations at 15k); optional fixed-seed switch.
3. F1 — revert `cross_approximation` to the `0c06a4a` version unless a gain can be shown.
4. N2 — widen the Windows workflow trigger.
5. F5 — combined-field form in the compressed mixed sheet + PEC path.
6. F6 — documentation and a forward-error indicator.
7. Kernel evaluations stay near 30 % of N² at every size tested (27 % at 15k, 32 % at 21.5k), so the compressed
   build is still quadratic in practice. That, not factorisation (≈10 % of time), is the scaling limit; nested
   bases or a proxy-surface scheme would be the next real step.

## 7. Not verified

Windows execution by me (CI log only); non-AVX hardware; above 21,514 unknowns; fallback memory behaviour after a
validation rejection on a large problem; memory forecast at >20k; GPU and body-of-revolution paths; checkpoint
resume across versions. The 21.5k timings are one or two runs each on a noisy host — the memory figures and
coefficient counts are deterministic, the time differences of a few percent are not.

## 8. Reproduce

```
S=<scratch>; for c in 6a1e8a5:main 0c06a4a:c0 1431a4d:old d2ab8fc:new; do git worktree add -f --detach $S/r2/${c#*:} ${c%:*}; done
# geometries: ../ghost-2d-accuracy-efficiency-review/geo ; link as $S/r2/geo, scripts as $S/r2/t
bash scripts/acc.sh $S 1|2|3                 # dense + compressed on head, compared with earlier outputs
python scripts/audit.py $S/r2/new/tools/GHOST geo/circ_coat.geo 0.6 meters
python scripts/inject2.py $S/r2/new/tools/GHOST geo/kite_pec.geo 3.0 meters REF.npz 0.1 k8 1
bash scripts/time1.sh $S ; bash scripts/time2.sh $S ; python scripts/tab2.py raw/time1.log raw/time2.log
python scripts/etatest.py $S/r2/new/tools/GHOST geo/kite_pec.geo 34 meters 1.0 out.npy
pip install --target zigpkg ziglang==0.13.0; PYTHONPATH=zigpkg python ghost_backend/twod/assembly/native/build.py --reproduce-windows-far --output-dir out
```

Raw data: `raw/acc*.log`, `raw/aud*.log`, `raw/inject2.log`, `raw/time1.log`, `raw/time2.log`, `raw/tab2.md`,
`raw/eta_and_forecast.log`, `raw/tests_new.log`, `raw/ci.log` (Windows Actions log), `raw/json/*.json`.
