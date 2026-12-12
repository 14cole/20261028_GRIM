# Final independent review — GHOST 2D `ghost-2d/accuracy-and-efficiency` @ `28bd5c9`

| | |
|---|---|
| Baseline | `main` @ `6a1e8a5` |
| Reviewed head | `28bd5c95e40edd122a0d0e3b36525b4e1a695404` (18 commits; the six new ones verified) |
| Earlier reviews | `ghost-2d-accuracy-efficiency-review/` (head `1431a4d`), `ghost-2d-rereview-d2ab8fc/` |
| Compared revisions | `main`, `d2ab8fc` (previous head), `e9fe4c1` (size limit, cache still present), `28bd5c9` (head) |
| Host | Linux x86-64, 4 cores, ~15 GiB, Python 3.13, NumPy 2.4.6, SciPy 1.17.1; one solve at a time, one thread, fresh processes |
| Windows | Not run by me; Actions run 49012416718 verified through the API and its log |
| Product code modified | None |

## 1. Decision

**APPROVE.** No merge blockers remain.

The one blocker from the previous round (N1) is resolved, the sample-cache removal is supported by my
measurements, and I found no new regression. The implementation is mature enough to merge; the remaining
items are optional and listed in section 6. I recommend stopping the optimisation cycle here.

## 2. N1 — large-problem regression: resolved

Rule on the head (`compressed/hmatrix.py` lines 46–49 and 261–264): the relaxed separation test applies only
when both clusters hold at most 1,024 unknowns; larger pairs use the strict test.

| Case | Unknowns | Revision | Total s | Peak MiB | Forecast MiB | Max rank | Coefficients |
|---|---|---|---|---|---|---|---|
| Kite PEC 34 GHz | 21,514 | main | 491 | 2869 | 4746 | 184 | 127.3 M |
| | | `d2ab8fc` | 527, 489 | 3894 | 4591 | 330 | 146.7 M |
| | | `e9fe4c1` | 401, 401 | 2730 | 4616 | 185 | 129.8 M |
| | | **head** | **379, 379** | **2727** | 4616 | 185 | 132.8 M |
| Asymmetric body PEC 34 GHz (no mirror axis) | 22,007 | main | 517 | 3031 | 5069 | 212 | 140.9 M |
| | | `d2ab8fc` | 448 | 2975 | 4904 | 258 | 147.1 M |
| | | **head** | **396** | **2888** | 4930 | 213 | 142.1 M |
| Asymmetric body PEC 47 GHz | 30,277 | main | 1100 | 5347 | 9071 | 231 | 237.9 M |
| | | **head** | **948** | **4873** | 8830 | 294 | 235.9 M |
| Asymmetric dielectric 5.4 GHz (two densities) | 19,436 | main | 177 | 1971 | 4423 | 88 | 77.9 M |
| | | `d2ab8fc` | 235 | 2561 | 4192 | 104 | 92.6 M |
| | | `e9fe4c1` | 196 | 2891 | 4238 | 88 | 82.1 M |
| | | **head** | **137** | **1717** | 4238 | 88 | 72.0 M |
| Kite PEC 24 GHz | 15,322 | main / `d2ab8fc` / `e9fe4c1` / head | 217 / 173 / 173 / 171 | 1692 / 1643 / 1629 / 1628 | 2715 / 2591 / 2600 / 2600 | 138 / 170 / 138 / 138 | 63–65 M |

Answers to the specific questions:

* **Resolved?** Yes. At 21.5k unknowns the head is 1.30× faster than main with 5 % less peak memory (was 0.90×
  and +37 %). Codex's figures (381–477 s, 2724–2764 MiB, rank 185, 132.8 M) match mine.
* **Does it generalise?** On a body with no mirror axis the head is 1.30× faster than main at 22k and 1.16× at
  30k, with 5 % and 9 % less memory. Notably the previous head was *not* bad on that body (448 s, 2975 MiB), so
  the original blow-up was shape-dependent; the two-density dielectric shows it again (+30 % memory on
  `d2ab8fc`) and the limit removes it there too.
* **Is 1,024 justified?** It is an empirical cap, not derived. It works on the three large shapes tested and
  bounds one extra pair at 16 MiB as the comment says. It does not bound the *sum* over an interaction list, but
  measured ranks and peaks show the aggregate is controlled: max rank returns to main's value wherever the top
  clusters exceed the cap. At 30k (clusters of 946 at the capped level) rank is 294 vs 231 on main and the head
  still uses less memory.
* **Discontinuity at the threshold?** None seen. Kite at 16,282 unknowns (level size 1,018, relaxed) vs 16,630
  (1,039, strict): 202 → 208 s, 1795 → 1821 MiB, rank 145 → 147 — proportional to size.
* **Would global `ETA = 1.0` be better?** No. Below ~10k it costs 7–11 % peak memory (previous review); at 21.5k
  the head (379 s, 2727 MiB) beats the forced-1.0 run from the previous round (451 s, 2865 MiB, different
  session). The size-limited rule keeps the small-problem saving without the large-problem cost.
* **Forecast conservative?** Yes at every size: forecast/measured peak is 1.5–1.7× for PEC up to 30k and 2.5× for
  the dielectric case. It never under-predicted.
* **Beyond 21.5k?** No deterioration against main, but the lead narrows (1.30× at 22k, 1.16× at 30k, single runs).
  Both branches grow steeply: kernel evaluations stay at 26–32 % of N², so the build is quadratic in practice.
  That is a property of the method on both branches, not a regression.

Fields: head vs main 1.1e-12–2.8e-12 at 21.5k, 22k and 30k; two head runs at 21.5k bit-identical.

## 3. F1 — removing the sample cache: correct decision

`e9fe4c1` (limit + cache) vs head (limit, simple fit), same session:

| Case | Unknowns | `e9fe4c1` s / MiB | Head s / MiB |
|---|---|---|---|
| Kite PEC 34 GHz | 21,514 | 401, 401 / 2730 | 379, 379 / 2727 |
| Asymmetric dielectric 5.4 GHz | 19,436 | 196 / **2891** | 137 / **1717** |
| Kite PEC 24 GHz | 15,322 | 173 / 1629 | 171 / 1628 |
| Coated egg 3 GHz | 9,133 | 40, 42 / 646 | 43, 41 / 646 |
| Kite PEC 12 GHz | 7,886 | 51, 49 / 635 | 50, 50 / 634 |
| Airfoil 2.7 GHz | 7,850 | 31, 31 / 544 | 31, 31 / 546 |
| Asymmetric dielectric 2 GHz | 7,610 | 37, 38 / 676 | 36, 35 / 676 |

At mid sizes the two are indistinguishable. At scale the cache is slower, and on the large two-density case it
costs 68 % more peak memory and 43 % more time — the multi-density situation Codex asked about is exactly where
the cache hurts most. The cache saves 2–3 % of coefficient evaluations on single-density cases and *increases*
them on the large dielectric (82.1 M vs 72.0 M). Removal is justified; ~80 lines and two helper functions gone.

Side effect: compressed-vs-dense agreement on multi-density cases is marginally looser than on `d2ab8fc`
(kite dielectric 2.6e-12 vs 9.6e-13, airfoil P2 6.3e-12 vs 1.9e-12) — still far inside every limit.

## 4. Other findings — final disposition

| ID | Status | Evidence on the head |
|---|---|---|
| N1 | **Resolved** | Section 2. |
| F1 | **Resolved** | Section 3. |
| F2 | Medium → **Low, accepted residual** | New test `test_construction_fault_outside_calibration_rows` injects before validation and is rejected by the random draw (read and run). My injection matrix: block-wide, 128 contiguous, 32 random rows → 11/11 rejected, correct answer via the tiled backend; 8 random rows → 2/8 rejected (0.4–0.6 % error when missed); 1 random row → 1/8 rejected (0.1 %). Same statistics as before, as expected: detection needs the fault to touch a validation row. The miss probability is now reported. More rows per leaf cost ~3 % kernel work each and move single-row detection only from ~3 % to ~6–12 %; not worth it. A different kind of check (random-vector products per block) would be the real upgrade — future work. |
| F3 / N2 | **Resolved** | Run 49012416718: push, head `28bd5c9`, `windows-2022`, success; DLL hash `dff10d91…` asserted and loaded; `Ran 56 tests … OK`; foil2 audit ≤1.45e-13, field ≤6.1e-13. Workflow now triggers on pushes to `main` and the branch and on pull requests to `main`, with path filters and read-only permissions. DLL unchanged since my byte-identical rebuild. |
| F4 | Resolved (previous round) | Dense head = dense main exactly on 14 first-order cases. |
| F5 | Medium, deferred | Compressed mixed sheet + PEC vs dense 8.3e-5, unchanged. Pre-existing. |
| F6 | Low, deferred | Coated circle: 1.0105e-12 / 2.47e-10 (was 1.0048e-12 / 2.38e-10). A 0.6 % shift in a quantity already at the limit is not meaningful. Reasoning from the previous review stands: no automatic tighter rebuild; document the limit as sampled; an opt-in 1e-13 tolerance is a reasonable extra. |
| F7 | Low, deferred | Export text/metadata; unchanged. |
| F8 | Low, deferred | Faceting error; unchanged, pre-existing. |
| N3 | Low | Forced rejection at 7,886 unknowns: silent fallback to the tiled backend, correct to 5e-15, peak 1298 MiB (normal 638, dense 3050) and several times slower. Safe on memory (about 2× the compressed peak, well under dense), but a user only learns of it from the backend field. A one-line warning would help. |

## 5. Accuracy on the head and whole-branch comparison

* 56 regression tests pass (41 s).
* 19 dense/compressed pairs: dense head vs dense main 0 (exact) on first-order cases, ≤3e-15 otherwise;
  compressed vs dense 5e-14–6e-12 (1e-10 coated circle; 3e-10 and 1e-9 for the two cases that fail the condition
  gate on both branches; 8.3e-5 for F5).
* 16 full-row audits of mine: 1.1e-13–1.0e-12, including the asymmetric body (1.4e-13) and asymmetric dielectric
  (1.4e-13). The five driver audits (`kite3`, `foil2`, `foil3`, `trap2`, `step2`) reproduce Codex's values to
  three digits (1.75e-13, 1.65e-13, 1.99e-13, 8.05e-14, 1.31e-13).
* Analytic cylinder agreement carries over because dense head equals dense main exactly.
* Validation row error at 15k–30k: 1.9e-12–3.4e-12 against a limit of 1e-11 — margin ~3×, rising slowly with size.

Head against main, all single-thread:

| Case | Unknowns | Method | Main s | Head s | Speed-up | Main peak MiB | Head peak MiB |
|---|---|---|---|---|---|---|---|
| Kite PEC 12 GHz | 7,886 | dense | 80 | 67 | 1.19× | 3051 | 3048 |
| Kite PEC 24 GHz | 15,322 | compressed | 217 | 171 | 1.27× | 1692 | 1628 |
| Asymmetric dielectric 5.4 GHz | 19,436 | compressed | 177 | 137 | 1.29× | 1971 | 1717 |
| Kite PEC 34 GHz | 21,514 | compressed | 491 | 379 | 1.30× | 2869 | 2727 |
| Asymmetric PEC 34 GHz | 22,007 | compressed | 517 | 396 | 1.30× | 3031 | 2888 |
| Asymmetric PEC 47 GHz | 30,277 | compressed | 1100 | 948 | 1.16× | 5347 | 4873 |

Earlier rounds add: 1.2–1.3× and 5–11 % less memory for compressed cases at 2k–9k unknowns, 2× for dense mixed
sheet + PEC, no change at P2/P3. Nowhere in the tested range is the head slower or heavier than main.
Full table with stage times: `raw/tab3.md`.

## 6. Optional future work (none blocking)

1. N3: emit a warning when the hierarchical operator is rejected and another backend is used.
2. F5: use the combined-field form in the compressed mixed sheet + PEC path.
3. F6: describe the 1e-12 limit as a sampled quantity; report condition × backward error; optional tight tolerance.
4. F2: a block-level random-vector check if stronger protection against few-row faults is ever wanted.
5. Scaling: kernel evaluations are ~25–30 % of N² at every size; a nested-basis or proxy-surface construction
   is the next real step for problems well above 30k. This is new work, not a correction.
6. Keep a ≥20k asymmetric case in the benchmark driver (the kite has a mirror axis); `scripts/mkblob.py` and
   `geo/blob_pec.geo` are provided.

## 7. Not verified

Windows execution by me (CI log only); non-AVX hardware; above 30,277 unknowns; GPU and body-of-revolution paths;
checkpoint resume across versions. Timings at 19k–30k are one or two runs each; where repeated they agree within
1 % in this session (379/379, 401/401), but earlier sessions on this host showed ±10 %.

## 8. Reproduce

```
S=<scratch>; for c in 6a1e8a5:main d2ab8fc:prev e9fe4c1:cache 28bd5c9:fin; do git worktree add -f --detach $S/r3/${c#*:} ${c%:*}; done
python scripts/mkblob.py <geo dir>                       # asymmetric body (PEC and dielectric)
bash scripts/ta.sh $S ; bash scripts/tb.sh $S ; bash scripts/tc.sh $S     # timing groups (one at a time)
bash scripts/acc.sh $S 1|2|3                             # dense + compressed pairs on the head
python scripts/audit.py $S/r3/fin/tools/GHOST geo/blob_pec.geo 6.0 meters
python scripts/inject2.py $S/r3/fin/tools/GHOST geo/kite_pec.geo 3.0 meters REF.npz 0.1 k8 1
```

Raw data: `raw/ta.log`, `raw/tb.log`, `raw/tc.log`, `raw/tab3.md`, `raw/acc*.log`, `raw/aud*.log`,
`raw/inject.log`, `raw/fallback.log`, `raw/tests_fin.log`, `raw/ci2.log`, `raw/json/*.json`.
