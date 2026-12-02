# Fully nonlocal thin magnetic films on main 043e9c8

Forced Dense finished the same fixed-mesh solve 63.2% to 73.2% sooner than main's Automatic selection on two additional geometries, on both Windows and Linux. In each of the four pairs, Automatic selected tile Compressed. Dense used 1.38 to 1.46 GiB more process-tree resident memory. Neither method created an original-matrix residual spool. The maximum difference at any of 180 monostatic angles was 9.12e-15 of the corresponding channel peak.

## Geometry and admission

Both 3 GHz fixtures derive from the public q4 tests on Claude's branch at 969d6af. The ring is a closed 96-edge polygon of diameter 0.764 m, about 24 wavelengths in perimeter. It has 5,184 panels and 10,368 unknowns. The other fixture consists of two disconnected, gently bent, 0.50 m strips about 0.20 m apart. It has 5,200 panels and 10,404 unknowns. Both use the original coordinates, 0.5 mm thickness, relative permittivity 3.2 − 0.02i and relative permeability 1.4 − 0.08i. These shapes have different connectivity from the open S-shaped film studied previously.

Every planner returned two nonlocal rows, one per polarization, with two unknowns per node. Compressed was tile-only. The production planner admitted Dense with its 20% headroom and an in-memory residual. Dense/Compressed peak forecasts were 3.827/2.755 GiB for the ring and 3.851/2.769 GiB for the disconnected pair. Both solvers published and passed their respective discrete-system quality gates.

## Same-host fixed-mesh pairs

Every method used the native libraries, one fresh process tree and exactly the same P1 mesh and excitation. One independent hosted runner was allocated per pair. Linux ran Automatic before Dense, Windows reversed the order. The elapsed times include Python startup, an additional Automatic planning probe, the numerical solve and recovery output.

| Platform and shape | Dense seconds / GiB RSS | Automatic tile seconds / GiB RSS | Wall time saved | TE / TM normalized peak change |
|---|---:|---:|---:|---:|
| Ubuntu closed ring | 66.52 / 3.591 | 227.10 / 2.129 | 70.7% | 1.62e-15 / 7.77e-15 |
| Windows closed ring | 132.08 / 3.534 | 436.69 / 2.106 | 69.8% | 2.76e-15 / 9.12e-15 |
| Ubuntu disconnected strips | 99.89 / 3.616 | 271.49 / 2.151 | 63.2% | 3.58e-15 / 5.90e-15 |
| Windows disconnected strips | 100.35 / 3.525 | 375.04 / 2.141 | 73.2% | 3.92e-15 / 6.02e-15 |

These are single pairs per geometry and host, sufficient to resolve the prespecified 20% margin on these fixtures. The field comparison measures agreement between backends on the same discretization. It cannot establish the continuum solution's accuracy.

## Hardware and reproduction

All four runners reported two physical cores and four logical CPUs. The Ubuntu runners had 15.33 and 15.61 GiB RAM; Windows had 15.995 GiB. The local Linux workspace has five visible CPUs with a cgroup quota equivalent to four. The repository's self-hosted runner inventory returned HTTP 403 to this integration. No eight-physical-core or physical 32 GiB machine was verified. Large-core throughput and a general Dense/Compressed crossover remain unmeasured by this study.

Source and acceptance rules are in SHAPE_STUDY_PLAN.md; the fixture source coordinates are public, and the harness changes only density and electromagnetic properties. Run the following in this directory to recheck the recorded backend, storage, mesh and error criteria. Each fresh run deletes its temporary geometry and field arrays. Scalar records include native hashes, per-channel errors, forecasts, actual spool observations, BLAS configuration, wall time, RSS, and Windows private bytes.

```sh
gh run view 46974858925 --repo 14cole/20261028_GRIM --log > shapes.log
python score_multishape.py shapes.log shape_scalars.json
```

- Fixed-mesh comparisons https://github.com/14cole/20261028_GRIM/actions/runs/46974858925

## Standard certified ring and actual experimental dispatch

Run the same ring through the normal Standard Automatic mesh workflow. GHOST uses the qualified P1 base/fine pair for thin layers. It priced 5,184 panels / 10,368 unknowns at base and 7,776 / 15,552 at fine. Automatic retained the normal adaptive mesh controls and Standard gate. Dense forecast peaks were 3.83 and 8.00 GiB. Both backends fit, both polarizations required the nonlocal operator, and none of these runs created a residual spool.

The finer ring failed GHOST's unchanged condition threshold. Every method on every revision reported condition 1.20024e6 against the 1.0e6 limit. No certified ring field was published. The fixed mesh on the same shape had condition 699,512. A successful fixed-mesh comparison must therefore not be interpreted as a certified ring result.

| Product, Ubuntu runner | Automatic selection | Automatic wall s / peak GiB | Same-host forced Dense wall s / peak GiB | Certified outcome |
|---|---|---:|---:|---|
| Main 043e9c8 | Tile Compressed | 721.22 / 4.345 | 212.63 / 7.694 | Both refused |
| Initial routing 004da15 | In-memory Dense | 240.05 / 7.681 | 236.71 / 7.680 | Both refused |
| Final routing ca0efd9 | In-memory Dense | 140.98 / 7.682 | 138.12 / 7.756 | Both refused |

Each row used a different host; the two revisions' elapsed times cannot establish a change in solver speed. The candidate dispatch workflows marked the ring publication test failed because the field comparison was impossible. This is separate from the final research SHA's tracked suite: 82 tests passed on native Windows and 82 on native Ubuntu.

The initial routing candidate also completed a fixed-mesh ring public-entry check on Windows. Actual Automatic selected and executed Dense in 132.23 s / 3.534 GiB. Same-host explicit Dense took 130.22 s / 3.544 GiB. Both published 5,184 panels, passed the discrete gate, wrote no residual spool, and had zero numerical difference at all 180 angles in both polarizations. This pair verifies dispatch; the time advantage over tile comes from the separately measured matched main runs.

- Main certified ring https://github.com/14cole/20261028_GRIM/actions/runs/46975796204
- First routing candidate, Windows fixed and Ubuntu certified https://github.com/14cole/20261028_GRIM/actions/runs/46977101282
- Final candidate, Ubuntu certified ring https://github.com/14cole/20261028_GRIM/actions/runs/46977999570
- Final candidate, complete OS suites https://github.com/14cole/20261028_GRIM/actions/runs/46977998584

## Standard certified disconnected strips

After the ring refusal, we ran the other geometry from the original fixed-mesh plan with the shipped Standard policy. The runs used both polarizations and 180 monostatic angles at 3 GHz. The certified mesh has 5,228 panels and 10,460 unknowns at base, then 7,832 panels and 15,668 unknowns at fine. The planner priced the fine-mesh Dense peak at 8.11 GiB and both backends passed the 20% headroom test. Both the planning probe and the actual certification reported the same mesh counts.

Main Automatic selected tile Compressed and published in 599.76 s at 4.398 GiB peak RSS. The same host completed explicit Dense in 221.82 s at 7.869 GiB. Dense saved 63.0% of full-job time and used 3.47 GiB more resident memory. Both methods published the same fine mesh and wrote no original-matrix spool. The maximum complex difference was 3.08e-14 of channel peak for TE and 2.75e-14 for TM. The convergence metrics differed in their last digits.

The candidate at ca0efd9 selected in-memory Dense through the public Automatic entry point. On the same Ubuntu host, Automatic published in 250.53 s at 7.881 GiB peak RSS and forced Dense published in 243.95 s at 7.818 GiB. They certified and published the same fine mesh. All 360 complex samples were identical and neither method created a residual spool. The fine condition estimate was 684,530 against the 1,000,000 limit. Peak-normalized base-to-fine changes were 1.2734e-5 for TE and 1.1071e-5 for TM. These are convergence measurements. Continuum field error was not measured on the strips.

The main pair and candidate pair ran on different two-core Ubuntu hosts. The speed result compares methods within the main host. The candidate pair verifies that public Automatic actually selected Dense and published. The stacked research head 6d6ad0d adds a fixed-mode batch-worker change. Its full suite passed 84 tests on Windows and 84 on Ubuntu. The geometry experiments used the routing revisions identified in their tables.

The scalar archive is `ring_certified_and_dispatch.json`. To regenerate it from the four complete Actions logs, use `python read_certified_results.py main-ring.log initial-dispatch.log final-ring.log ring_certified_and_dispatch.json --strips-log certified-strips.log`. Each log can be downloaded with the `gh run view ... --log` command shown above, substituting the run numbers in the links.

- Certified disconnected strips https://github.com/14cole/20261028_GRIM/actions/runs/46978953163
- Stacked research head, complete OS suites https://github.com/14cole/20261028_GRIM/actions/runs/46979052063
