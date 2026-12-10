# Fixed-order Compressed bistatic study

**Recommendation.** Proceed with an explicit Compressed option for 2D bistatic specified-mesh runs after independent review. Keep Dense as the default. The best reason to offer Compressed is that a user can finish a solve within their RAM grant. Both measured sizes took longer on Compressed. The largest complete test reduced peak RAM from 1,356 to 495 MiB.

The prototype is on `research/bistatic-compressed`, based on release `6ca43a6`. Core implementation `085fa14`; wide-grid bookkeeping correction `d02151d`. It runs through the public survey API and frequency scheduler. It uses the existing compiled libraries. The released GUI still offers Dense for bistatic.

## Complete solve cost

The input was the supplied dielectric square scaled to 0.4 m sides, relative permittivity 4 − 0.2i, at 12 GHz. Each run used P1, 180 incident directions, 181 independently ordered receiver directions and both polarizations, or 65,160 signed complex amplitudes. The table includes interpreter startup and output handling. Each process used one pinned logical CPU, one solver thread and an 8 GiB grant. Process-tree RSS was sampled externally every 25 ms.

| Panels | Unknowns per polarization | Dense wall / peak RSS | Compressed wall / peak RSS | Worst full-grid difference from same-mesh Dense |
|---:|---:|---:|---:|---:|
| 1,536 | 3,072 | 19.6–22.6 s / 430–432 MiB | 76.1–105.5 s / 304–305 MiB | 7.2e-13 |
| 3,072 | 6,144 | 91.3 s / 1,356 MiB | 136.3 s / 495 MiB | 3.7e-13 |

At the smaller size the order was Dense, Compressed, Compressed, Dense. Within each backend the repeated fields were bit-identical. The larger size was one pair. Other processes shared the host, so the precise timing ratios are host- and workload-specific. At the larger size Compressed saved 63.5% of peak RAM and took 49.3% longer. Building the hierarchical operators took 112.2 s. Evaluating the receiver fields took 1.4 s. Timers for nested stages can overlap.

Each Compressed run constructed one hierarchical factor object per polarization and reused it across incident directions. Both operators contained genuine low-rank far-field blocks (22 interaction lists per polarization at the smaller size, 54 at the larger). Some builds internally retry the approximate inverse. Doubling the Dense panel density changed the fields by 1.18e-5 VV and 9.83e-6 HH of peak. Agreement between backends on a given mesh measures a different error than spatial refinement.

At a separately tested 0.48 GiB grant, a 3,072-unknown, 3 GHz square completed with Compressed while Dense refused at its 0.56 GiB estimate. The Compressed result agreed with funded Dense to 1.36e-12 VV and 8.88e-13 HH of peak. This used a software grant on a machine with more physical RAM. See [scale.json](results/scale.json) and [admission.json](results/admission.json).

## Numerical and execution checks

- **Independent reference.** Nine Dense/Compressed comparisons used off-centre lossy magnetic dielectric cylinders and coated conducting cylinders, fixed P1/P2/P3, and an analytical circular-cylinder series over the complete 6 × 12 angle grid. The largest backend difference was 5.39e-11 of Dense peak. This occurred in a coated P2 system with 3,072 unknowns and real hierarchical far blocks. Its error against the circular series was 1.53e-7. Across all nine cases the worst series difference was 8.06e-5. These polygonal meshes approximate circles. [Order study](results/orders.json)
- **Material coverage.** Of 24 order/material combinations on eight shipped examples, 22 returned both channels with all quality checks passing. The maximum difference from Dense was 2.15e-13 of channel peak. Both backends correctly requested P1 for a collapsed thin dielectric at P2/P3. Small fixtures exercised the tiled path. A tiled factor can store dense tiles when there is insufficient rank reduction to compress them. [Material results](results/materials.json)
- **Boundary and quality refusals.** A separate ordinary impedance sheet and PEC conductor require the combined sheet/conductor formulation used by Dense P1. Compressed's sheet assembly omits that term. The prototype refuses this combination before matrix assembly and directs the user to Dense P1. Explicit inner/outer coating boundaries worked at all three orders. On a nested two-material pentagon both backends refused at the same estimated condition, 1.14022e6 against the standard 1e6 limit. [Guard results](results/guards.json)
- **Receiver and frequency order.** Unequal, reordered 37 × 521 and 263 × 5 angle grids exercised receiver indexing and incident batching across the 256-right-hand-side boundary. Both layouts agreed with Dense to 2.55e-15 of peak or better. For each polynomial degree a separate three-frequency test exercised sequential and two-worker execution, reopened recovery, and read every exported incidence file. Worker output agreed with Dense within 3.74e-14 across these tests. [Grid results](results/grid.json) · [Sweep results](results/sweep.json)
- **Platforms.** On Windows Server 2025 and Ubuntu 24.04, the 2,560-unknown P2 test constructed hierarchical factors with 22 far lists for each polarization. Both platforms agreed with Dense to within 1.6e-12 of peak and passed the worker, recovery and export checks. Final source d02151d also passed callback-free, one- and two-frequency sweeps over 769 receivers. Each labelled sample agreed with Dense within 2.8e-14 of peak. [Final hosted checks](https://github.com/14cole/20261028_GRIM/actions/runs/48451738385)

## RAM accounting and outstanding limits

The scheduler now forecasts the requested backend and budgets separately for the incidence × receiver grid, both polarizations and recovery export. A 360 × 720 grid with disk recovery and a 0.95 GiB grant was refused before computing the fields because the existing serializer was forecast to need 1.49 GiB. A tighter grant can also reduce the number of active frequency workers. A P1 Dense serial API call previously could ignore an explicitly supplied grading setting. On this branch the Dense and Compressed comparisons used the same requested mesh in parent and worker processes.

The 360 incident × 1,080 receiver grid exposed two separate effects.

1. With ordinary Python result dictionaries and one frequency, the first prototype completed the solve, then used 1,169 MiB of process memory counting objects for a subsequent frequency that did not exist. The second commit removed that final walk. At the same 1.08 GiB grant the corrected process peaked at 731 MiB and both channels retained identical field hashes. For earlier unmodified results, the prototype uses the fixed row layout to budget the memory of results still held by the process. In a two-frequency run the bounded accounting allowed both frequencies to complete at a 2.6 GiB grant, peaking at 1,243 MiB. At 1.08 GiB the first completed and the second was refused. Callbacks that may modify an earlier result still require the general-purpose memory walk before later frequencies. [Two-frequency record](results/plain-two-funded.json) [Before](results/grid_budget_plain_overrun.json) · [After](results/grid_budget_plain_final.json)
2. The existing grid allowance is conservative for compact output. At a 2 GiB grant this 80-unknown problem took 158 MiB and produced 777,600 field samples with both channels together occupying 53.4 MiB. At 0.60 GiB the planner forecast 0.72 GiB and the solver refused. This is an opportunity to price compact fields more accurately. Plain dictionaries, the compact arrays, intermediate projection buffers and on-disk recovery export have different memory costs. [Compact return](results/grid_budget_funded.json) · [Refusal](results/grid_budget_tight.json)

The acceptance threshold for backend comparison in these checks was 1e-8 of peak per polarization over the signed complex field. The normal solver condition, residual and quadrature checks also applied. Every physical comparison used the same mesh for both backends. None of these measurements establishes a global error bound or a Dense/Compressed switching size.

## Release decision and next review

1. Start with explicit Compressed on fixed, globally sized P1/P2/P3 CPU-double meshes. Dense remains the better default in the measured workload. No GUI setting, adaptive-order search or certified Compressed mode is included in this research branch.
2. Before exposing the control in the GUI, test a held-out many-region geometry and a wide multi-frequency grid on a physical 32 GB Windows or Linux workstation close to its grant. Exercise cancellation, pool-worker memory deferral and a refusal from the iterative solver. Verify fields and exported axes against funded Dense, record all attempts, and verify the physical process-tree peak. Compare independently chosen fixtures before inspecting the stored outputs. Reference checks should include a case with an independent analytical answer.
3. A separate study could price compact outputs and polarization pairing more accurately. Bistatic can reserve RAM for an optional polarization partner while building the two Compressed operators sequentially. Measure admission changes against actual peaks before widening pool sizes.
4. A future Automatic routing decision needs results across multiple shapes, electrical sizes, angle grids and CPU grants. These tests do not establish a speed crossover. macOS, a physical 32 GB desktop and problems larger than 6,144 unknowns were outside this study.

## Reproduction and evidence

Run the commands from the repository root with GHOST's Python dependencies installed. The timing study additionally uses psutil. The scale runs used one CPU and one BLAS thread. Use equivalent CPU affinity for a timing comparison.

```sh
python research/bistatic-compressed/sweep.py tmp-results/sweep.json
python research/bistatic-compressed/orders.py --root . --out tmp-results/orders
python research/bistatic-compressed/materials.py tmp-results/materials.json
python research/bistatic-compressed/admission_check.py tmp-results/admission
python research/bistatic-compressed/grid_check.py . tmp-results/grid.json
python research/bistatic-compressed/guards.py tmp-results/guards.json
python research/bistatic-compressed/measure.py --raw tmp-results/scale --panels 1536 --mode dense --label a1
python research/bistatic-compressed/measure.py --raw tmp-results/scale --panels 1536 --mode compressed --label b1
python research/bistatic-compressed/measure.py --raw tmp-results/scale --panels 1536 --mode compressed --label b2
python research/bistatic-compressed/measure.py --raw tmp-results/scale --panels 1536 --mode dense --label a2
python research/bistatic-compressed/measure.py --raw tmp-results/scale --panels 3072 --mode dense --label a1
python research/bistatic-compressed/measure.py --raw tmp-results/scale --panels 3072 --mode compressed --label b1
python research/bistatic-compressed/measure.py --raw tmp-results/scale --score --summary tmp-results/scale.json
python research/bistatic-compressed/compact_grid_budget.py . 1.08 tmp-results/grid_budget.json --plain --trace-size
python research/bistatic-compressed/retained_sizing.py . tmp-results/two.json --incidences 360 --receivers 1080 --budget 2.6
```

For the separate conditioning refusal, supply the nested fixture to `guards.py` with `--nested`. The file is at `2381889:audits/claude-2026-12-04/regroup-recovery/results/nested1200.geo` in the review history.

On final source the 142 applicable Linux regression tests passed with the updated fixed-Compressed expectation in [test-expectation.patch](test-expectation.patch). Two retired platform-specific tests were excluded. The previous expectation required every P3 Compressed request to raise an error. The replacement checks that a fixed request is accepted and that a certified request is refused.

The evidence archive contains both polarizations, angle axes and run records for the two timing sizes, the independent cylinder references and the RAM admission comparisons. The scale and order scripts can rescore its extracted files. Archive SHA-256 is `dcf1622a13c93545ecee3f2c4cd5f3ee880cf820e8da6b259cb2fe85e360088d`. [Download raw fields](results/fields.zip)
