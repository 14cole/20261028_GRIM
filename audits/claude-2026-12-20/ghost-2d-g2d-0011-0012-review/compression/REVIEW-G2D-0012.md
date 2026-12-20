# G2D-0012 · Independent test of the revised compression fit

Reviewer: claude. Reviewed source: `compression/` scripts and README at commit 9297c412e911e7ac553978283a20c6708900c6ed (guarded calibration-row shift plus list allowance 0.25), applied to product commit 9031e3af37857db4cd78c330b57722d0f03885a4 with overlays 01 and 06 in a disposable tree. Recorded 2026-12-20 UTC.

## Disposition

**Approved as a research record, with one new failure that narrows it. "Keep in research" is the right conclusion. The revised fit is not reliable across fit seeds.**

- At 2,208 sides the revised fit **fails the 1e-10 field audit for 3 of 8 fit seeds** (seeds 32, 33, 34). The lead's nine fits used seeds 28 to 30 only.
- Every one of those failing runs **passes every residual check** by a wide margin. Residual acceptance cannot see this error.
- At 2,304 sides all 8 seeds pass, but the worst is 9.90e-11: one percent of margin.
- The coverage guard changes nothing at 2,304. The whole improvement there comes from the tighter allowance.

I ran the study's own fit code unmodified except for one line in `shell.py` to read the inner radius from the environment. The launcher, comparison and all dense references are mine. Dense references come from unmodified main, one thread, and agree with the kit's dense solve to 6e-13 or better.

## What I executed

Linux x86-64, 4 cores, about 15 GiB, Python 3.13, NumPy 2.4.6, SciPy 1.17.1, one thread per process, shared host. 47 compressed solves and 8 dense references. Each compressed field is compared column by column with my dense field (channel-peak relative error, limit 1e-10), and each compressed solution is put back through the dense operator for the physical and equilibrated backward errors (limit 1e-12). Scripts and the full table: audit branch `claude/stoic-johnson-3i6k4f`, `audits/claude-2026-12-20/ghost-2d-g2d-0011-0012-review/compression/`.

## 1. The 2,304 factorial (eccentric core, eps 400, fit seed 28)

| Variant | HH field error | HH misses | Requests | Equilibrated |
|---|---:|---:|---:|---:|
| Original | 1.21e-10 | 43 | 19.95M | 5.7e-13 |
| Guard only | 1.21e-10 | 43 | 19.95M | 5.7e-13 |
| Allowance 0.25 only | 2.17e-11 | 0 | 21.66M | 1.7e-13 |
| Guard + 0.25 (revised) | 2.17e-11 | 0 | 21.66M | 1.7e-13 |

"Guard only" is bit-identical to the original and "allowance only" is bit-identical to the revised fit. So at this mesh the coverage effect is zero and the tolerance effect is everything, at 8.6 percent more requests. A different validation seed (7) gives the same field, as it should.

## 2. Revised fit across meshes and seeds (same case)

| Sides | Seeds run | Pass | Worst HH error | Requests |
|---:|---|---:|---:|---:|
| 2,048 | 28 29 30 | 3 of 3 | 3.63e-11 | 20.6M |
| 2,208 | 28 31 to 37 | **5 of 8** | **1.58e-10** | 19.6 to 20.6M |
| 2,304 | 28 31 to 37 | 8 of 8 | 9.90e-11 | 20.8 to 21.7M |
| 2,352 | 28 29 30 | 3 of 3 | 2.59e-11 | 21.4 to 21.9M |
| 2,400 | 28 31 to 35 | 6 of 6 | 5.17e-11 | 21.9 to 23.0M |

The 2,208 failures:

| Seed | HH error | HH misses of 361 | Physical | Equilibrated |
|---:|---:|---:|---:|---:|
| 32 | 1.17e-10 | 46 | 2.5e-14 | 1.7e-13 |
| 33 | 1.58e-10 | 82 | 1.1e-14 | 1.7e-13 |
| 34 | 1.18e-10 | 50 | 1.0e-14 | 1.7e-13 |

VV passes everywhere (worst 4.1e-12). All 28 runs pass both residual limits.

**Cost spike.** Confirmed removed: 2,208 and 2,400 now cost the same as their neighbours (rank 49 to 51, about 20 to 23M requests) instead of spiking. For scale, the weak-form fit with the guard at 2,208 passes at 2.33e-11 but needs rank 288 and 40.8M requests.

**Seed spread.** At a fixed mesh the HH error moves by a factor of 4 to 7 with the fit seed alone (2,208: 2.3e-11 to 1.58e-10; 2,304: 2.2e-11 to 9.9e-11). The median sits about 3 times under the limit. That is not enough headroom for this much spread.

## 3. False acceptance

I did not find a case where the changed normalization lets a bad residual through: my dense-operator audit ignores the kit's scale, and every revised run passes it.

The real gap is different and more important. The three failing runs have equilibrated error 1.7e-13, six times inside the limit, and are indistinguishable by residual from the passing runs at the same mesh. With condition number near 7.7e5, a 1.7e-13 residual only bounds the field error near 1e-7. **A residual pass is not evidence of a 1e-10 field.** Any acceptance rule built on residuals alone will accept these runs. Only a comparison with a dense reference caught them.

## 4. Different interface size ratio (2,304 sides, seed 28 unless noted)

| Core radius | Condition | Admissible | Original direct fit | Revised fit | Weak-form fit |
|---:|---:|---|---|---|---|
| 0.025, eps 400 | 681,219 | yes | field 9.4e-12 but **equilibrated 1.1e-12, 335 columns over** | pass, 3.1e-12 (2 seeds) | pass, 2.2e-11 |
| 0.07, eps 400 | 1.67e6 | no | 8.9e-11 | 7.1e-11 and 1.6e-11 | **VV 1.28e-10, 85 misses** |
| 0.07, eps 100 | 1.49e6 | no | 4.1e-11 (2 seeds) | 5.3e-12 (2 seeds) | pass, 2.2e-11 |

The small core adds a second, independent failure of the original direct fit, this one on residual with a good field. The revised fit repairs it. The larger-core cases exceed the 1e6 condition limit and are recorded as out-of-limit observations only; note the weak-form fit fails there in VV.

## 5. Not tested, and weaknesses in my own work

- **The 2,352 coverage counterexample was not run.** I ran only the guarded mode. I neither confirm nor dispute that an unguarded shift loses coverage there.
- **Shift-only at 2,208 and 2,400 was not run.** My separation of coverage from tolerance is established at 2,304 only. The lead's 69 HH misses for shift-only at 2,400 are unverified by me.
- I did not rerun the lead's seeds 29 and 30 at 2,208, 2,304 and 2,400, so I have not reproduced the stated 8.40e-11 worst case. My failures are on other seeds and do not contradict that count; they show it does not generalise.
- I did not instrument which equation blocks the calibration sample covers. The "two of four blocks missed" explanation for the spikes is consistent with the cost result but is the lead's inference, not my measurement.
- One geometry family (circular shell with an eccentric circular core), one material contrast per case, one frequency. Seeds are few: 8 at most per mesh.
- Shared host; timings are indicative only. Windows and macOS untested.

## Scope of this approval

Approved: the record as research, the removal of the cost spikes, the repair of the 2,304 seed-28 miss, and the conclusion to keep the method in research.

Not approved: any statement that the revised fit meets the 1e-10 field limit in general, and any acceptance of compressed results on residual checks alone. No product change, default change or threshold change is supported by this evidence.

## Suggested next questions for the lead

1. Why HH and not VV: all field failures on admissible cases are HH. A fit error concentrated in one block would explain both that and the seed sensitivity.
2. Whether a cheap field-level estimate exists (for example a few dense-operator probe columns) that separates seed 33 from seed 36 at 2,208. Residuals do not.
3. The 2,208 seed sweep is the smallest known reproducer: seeds 32 to 34 fail, 35 to 37 pass.
