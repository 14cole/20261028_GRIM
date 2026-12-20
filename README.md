# G2D-0013 · Compression on asymmetric material interfaces

**Keep the method in research.** The revised fit passed all 24 primary tests within the conditioning limit, covering 17,328 column comparisons. Four additional meshes failed the conditioning check in every seed pair. The largest apparent savings came from one of those excluded meshes. No default, fit tolerance in the product, quality threshold or RAM admission rule changed.

[Methods and proof](METHODS.md) · [Scorecard](scorecard.csv) · [Forecasts](forecasts.csv) · [Refusal](exceptions.csv) · [Replay](REPLAY.md) · [Independent review and held Windows plan](HANDOFF.md)

## Decision for the next round

1. Seek independent confirmation of a material-dependent efficiency gain. On the larger magnetic interface, guard plus quarter allowance reduced paired coefficient requests by 31.1% from 27.42 to 18.89 million. Maximum operator rank fell from 116 to 52. Inverse rank stayed 98. Retained operator storage fell from 434 to 395 MiB and process peak from 872 to 819 MiB. Maximum field error grew from 3.40 to 9.72 × 10⁻¹², inside the 10⁻¹⁰ target. The smaller magnetic case cost 10.9% more requests. No universal benefit.
2. Keep sample placement and accuracy decisions separate. On the nearly limit-conditioned 0.85 GHz mesh with 800 panels per loop, the field miss count fell from 63 VV angles to zero at about 4% more queries. All nine fit × validation combinations of the new method passed. Tightening alone fixed that miss. The guard alone did not. [Factorial](jobs/cross/comparisons.csv) · [Initial pairs](jobs/near/comparisons.csv)
3. Treat stronger fits as diagnostics. The 2,144-panel version failed the condition gate at 2.92 million. It used 77.7% fewer paired queries and 46.2% less peak RAM at matched seed 43. At fit seed 67 it missed 43 HH angles, peaking at 1.236 × 10⁻¹⁰ at 135°. A different validation stream reproduced identical fields. Halving the local allowance again lowered the peak to 6.36 × 10⁻¹¹ at 10.6% more queries. The condition failure persisted. Do not adopt this extra tightening or promote the larger savings. [Repeat](jobs/margin/details.csv)
4. A spatial sample cannot always cover every interface density even with an optimal selection rule. Three layouts need one more row. A targeted extra row fixed coverage on the 9,024-unknown example with zero field change. Keep this as a test of the validation design. [Proof and cost](METHODS.md)
5. Hold the desktop trial pending independent review and closure of prior tasks. No new solver mode or per-user choice.

## Primary survey

The control is the previous experimental C fit, **not the released solver**. The candidate adds a guarded midpoint shift and uses one quarter of the prior internal list allowance. Each case has one old request and three revised fits. Only the first seed pair is common to both arms. Peak-normalized VV or HH error is measured against a separate same-mesh dense LU. The final column compares shared coefficient requests at the matched seed. The linked tables include timings and all failures. Names identify shape, MHz and first or outer loop panel count.

| Geometry and MHz | Condition | Original field | Revised worst | Strict passes | Change in queries |
|---|---:|---:|---:|---:|---:|
| [ferrite_1400_2144](jobs/permeability/comparisons.csv) | 4.17e+05 | 3.40e-12 | 9.72e-12 | 3/3 | -31.1% |
| [ferrite_1400_720](jobs/ferrite/comparisons.csv) | 1.31e+05 | 2.26e-11 | 2.04e-12 | 3/3 | +10.9% |
| [gap_1130_864](jobs/gap/comparisons.csv) | 1.1e+05 | 1.92e-12 | 1.15e-11 | 3/3 | -0.8% |
| [petal_1070_1280](jobs/graded/comparisons.csv) | 1.32e+06 | 1.87e-11 | 3.21e-11 | 0/3 | +6.9% |
| [petal_1360_800](jobs/top/comparisons.csv) | 2.24e+06 | 1.96e-10 | 5.01e-11 | 0/3 | +5.5% |
| [petal_480_2144](jobs/offset/comparisons.csv) | 3.39e+05 | refused | 1.92e-11 | 3/3 | — |
| [petal_480_800](jobs/bottom/comparisons.csv) | 1.24e+05 | 1.75e-12 | 2.88e-12 | 3/3 | +1.0% |
| [petal_850_2144](jobs/wide/comparisons.csv) | 2.92e+06 | 1.10e-12 | 1.24e-10 | 0/3 | -77.7% |
| [petal_850_800](jobs/near/comparisons.csv) | 9.95e+05 | 1.54e-10 | 3.03e-11 | 3/3 | +4.0% |
| [split_850_800](jobs/split/comparisons.csv) | 1.45e+05 | 2.05e-12 | 9.97e-13 | 3/3 | +1.8% |
| [twins_730_704](jobs/twins/comparisons.csv) | 3.15e+05 | 1.74e-11 | 1.25e-11 | 3/3 | +2.6% |
| [weak_850_864](jobs/weak/comparisons.csv) | 1.06e+06 | 1.60e-10 | 2.45e-11 | 0/3 | +2.3% |

The original control met every check on six of twelve geometries. One case on the 0.48 GHz mesh rejected its hierarchical fit on sampled operator error and then rejected the tiled correction. It supplied no answer. All three revised runs on that mesh passed with field error at most 1.92 × 10⁻¹¹. No cost comparison is made for the refused control. The four over-limit geometries are retained in the denominator. They fail even when the field happens to agree. Among the other eight geometries, the 24 revised runs had maximum field error 3.04 × 10⁻¹¹ or less.

## Scope and resources

- Linux x86-64, 4 CPUs, 16 GiB cgroup, Python 3.13.5, NumPy 2.4.6, SciPy 1.17.1. Research trials used fresh one-thread processes with jobs overlapping. These are workload and accuracy observations. Single-run elapsed times on this shared host do not establish speedups. On the large magnetic case, old and new first-pair wall times were 130.5 and 77.7 s, process CPU 95.4 and 50.7 s. The other two revised wall times were 69.7 and 103.3 s.
- Primary survey, seed cross, margin test, coverage controls and analytic checks together produced 79 audited compressed runs in 21 batches plus one refusal. Each used both channels at 361 azimuths, 57,038 column comparisons in all. Repeats and 0/360° endpoints are counted. The extra 1- and 4-thread portability checks are separate. On their 320-panel magnetic cylinder, compressed fields reproduced bit for bit across threads, but dense reference digests differed. Both comparisons passed.
- For all delivered runs the maximum physical backward error was 3.72 × 10⁻¹⁴ and the maximum equilibrated error was 6.25 × 10⁻¹³. Some fields still missed the independent comparison. The maximum same-mesh magnitude and phase differences were 6.77 × 10⁻⁸ dB and 2.25 × 10⁻⁷ degrees. The weakest signal was only −43.87 dB relative to peak. This study cannot validate the proposed −80 dB range. Existing requirements remain in place.
- Against the smooth magnetic series, the dense VV error decreased from 4.03 × 10⁻⁴ to 1.01 × 10⁻⁴ to 2.55 × 10⁻⁵ at 320, 640 and 1,280 sides. HH decreased from 3.21 × 10⁻⁴ to 7.82 × 10⁻⁵ to 1.93 × 10⁻⁵. Both compressed fits follow the same near-second-order trend. At 1,280 sides physical discrepancies still reach 0.00017 dB and 0.00136°. Agreement with LU alone does not establish physical accuracy.
- The retained operator forecast was exceeded on six of 36 revised primary runs across two meshes, by up to 3.52% on the smaller magnetic mesh. The previous fit exceeded it by 84.2% on the over-limit large lobed case. On the 0.48 GHz large mesh the inverse rank reached 118 against a forecast of 97, even while retained operator bytes were below model. A 21.6% rank miss is not a measured 21.6% RAM overrun. Keep component estimates distinct from total process admission and the [prior sweep metadata study](https://github.com/14cole/20261028_GRIM/blob/9297c412e911e7ac553978283a20c6708900c6ed/forecast/README.md). No memory protection was weakened.
- Full solves reached 9,024 unknowns. The largest 20,224-unknown test covered layout only. No Windows execution, high-order basis, desktop concurrency trial, frequency-dependent material tables, independent physical solution for arbitrary shapes or automatic rollout. Remaining priorities are independent electromagnetic review, a deep-null control, matched reference timings only after review, and an explanation for the low-frequency inverse-rank bias across shapes.
