# Fixed-mesh bistatic Compressed release review

**Decision.** Offer Compressed as an explicit choice for globally sized, CPU double-precision 2D bistatic solves at P1, P2, or P3. The default is Dense. In the Solver tab choose **Bistatic → Solve specified mesh → Advanced → Linear solver → Compressed**. A checked mesh uses Dense P1. Returning to a specified mesh restores the user's manual selections. Mesh quality, residual and condition checks still apply to each explicit solve.

Product branch `feature/bistatic-compressed-specified`, commit `3a246338e62650e802fd20676005e8c7ca0a8c6d`. Base `main` at `6ca43a6`. The research prototype at `d648eab` supplied the numerical path. The product changes add the control, account for retained results in direct API sweeps, and give accurate diagnostics when a solver refuses the job or a sweep uses both tiled and hierarchical factors. All changes run with the distributed native libraries.

## Independent numerical checks

The two held-out P2 problems used 90 incident angles and 721 differently ordered receivers at two frequencies. At a 0.61 GiB software grant both produced all 259,560 requested complex values. Both built real hierarchical far blocks in each polarization and frequency. Each value was compared with its labelled same-mesh Dense counterpart.

| Geometry | Unknowns per polarization | Worst field difference divided by Dense peak | Peak RSS, Compressed / Dense |
|---|---:|---:|---:|
| Seven separate, different lossy dielectric materials | 1,288 | 3.35e-13 | 187 / 202 MiB |
| Six bonded materials with two four-way junctions | 1,250 | 1.89e-12 | 170 / 183 MiB |

A six-layer lossy magnetic cylinder checked the physics against an independently implemented analytic series. Doubling the number of chords on each boundary to 128 reduced the worst complex-field error from 1.08e-4 to 1.48e-5 of analytic peak. The fine-grid difference between Dense and Compressed was 6.54e-14. Unlike the two irregular cases, all of this cylinder's stored interactions were near-field blocks. The product rerun of the bonded case reproduced both polarizations on both frequencies. Full comparison criteria, literal inputs, raw field arrays, and fresh-process measurements are available. [Numerical checks](materials/README.md) · [Product rerun](materials/product-rerun.json)

The earlier 6,144-unknown P1 study provides a separate example where peak RAM fell from 1,356 MiB to 495 MiB and wall time increased from 91 s to 136 s. Its 0.48 GiB example completed with Compressed while Dense refused. These timings and RAM savings depend on the geometry, format of the returned fields, and angle grid. [Earlier study](../REPORT.md)

## Corrections found in review

- **Memory retained across frequencies.** A four-frequency direct API call with 180 incidents × 720 receivers peaked at 802 MiB under a 0.65 GiB software grant. It held earlier ordinary Python result rows while admitting the next frequency. The product accounts for those results before starting the next solve. It refused at 284 MiB, and at a funded 2 GiB grant it returned the same 1,036,800 complex values bit-for-bit. [Original result](budget/direct_budget.json) · [Corrected refusal](budget/product_tight.json) · [Funded result](budget/product_funded.json)
- **Output format matters.** In a distinct eight-frequency, 120 × 600 case, the product refused ordinary rows at 189 MiB under a 0.60 GiB grant. Compact output completed all 1,152,000 samples at 158 MiB. An ordinary-output run with two frequency workers completed at 959 MiB under a 2.35 GiB grant. [Ordinary](budget/direct_final.json) · [Compact](budget/direct_compact.json) · [Pool](budget/fresh.json)
- **Reason for a refusal.** An induced GMRES iteration failure on the second frequency left only the earlier, completed frequency recoverable. Its message now offers Dense on the specified mesh, with a fresh RAM check. Injecting a worker memory refusal deferred only that frequency to the parent and the full sweep finished. Canceling before start, after publication, and during the second polarization preserved the verified frequencies only. The worker failure and numerical stall were induced in tests. [Failure and recovery checks](recovery/summary.json)
- **Reporting the actual backend.** One real P2 sweep used tiled Compressed at 0.8 GHz and hierarchical Compressed at 7 GHz. The aggregate report previously showed the first frequency's factor for the entire sweep. The product reports `mixed` for that summary and identifies the actual factor per frequency. This was checked in the live UI, after reopening recovery, and in both per-incidence exports. [Export check](gui/mixed-summary.json)

## Platform and coverage

The 142 applicable archived regression tests passed on an isolated Linux export of the product commit. The archive documents the test sources and updated expectations. Two retired platform-specific tests were excluded. Dense comparison controls on ordinary monostatic and bistatic runs gave bit-identical fields. [Suite log](gui/suite-3a24633.log) · [Dense controls](budget/dense_controls.json)

The targeted hosted test opens the actual Solver tab, runs fixed P2 Dense and Compressed, checks a Dense P1 comparison, restores the manual controls, and reopens the stored fields on Windows Server 2025 and Ubuntu 24.04. [Hosted run on the final commit](https://github.com/14cole/20261028_GRIM/actions/runs/48454715801)

The many-material and grant-boundary measurements used a Linux container limited to 16 GiB and four CPUs. The physical 32 GB workstation test remains open. A useful deployment check is a representative job near the workstation's actual RAM grant, with several frequencies, many receivers, disk recovery, and independent peak process-tree measurement. This study establishes no speed crossover for Automatic and no Compressed mesh certificate.

## Reproduction

Run the following in this evidence directory with a separate product checkout. Use the same GHOST dependencies as the product and psutil for the external memory sampler. The direct-budget witness uses Linux's process resource counters. Run each large case separately for timings.

```sh
python recovery/exercise.py /path/to/product scratch/recovery
python budget/direct_budget.py /path/to/product direct --grant 0.65 --output tight.json
python budget/direct_budget.py /path/to/product direct --grant 2 --output funded.json
python budget/sweep_limit.py eight.json --root /path/to/product --n 8 --inc 120 --obs 600 --budget .6
python budget/sweep_limit.py compact.json --root /path/to/product --n 8 --inc 120 --obs 600 --budget .6 --compact
python budget/quick_checks.py /path/to/product quick.json
python gui/controls.py /path/to/product
python gui/check_mixed_summary.py /path/to/product scratch/gui-cross
```

The standalone fixture and analytical scoring instructions are in `materials/README.md`. For the Linux regression suite, extract `gui/archived_suite.zip` at the root of a disposable product export, set `QT_QPA_PLATFORM=offscreen`, `OPENBLAS_NUM_THREADS=1` and `OMP_NUM_THREADS=1`, then run `python suite.py .`. The test project writes run-specific output in that disposable export.
