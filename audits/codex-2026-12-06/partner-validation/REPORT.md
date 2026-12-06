# Dense partner reservation in frequency sweeps

Repository: 14cole/20261028_GRIM
Baseline: b541b71c123facdc9b9462f5c527c8d6d955cf3b
Subject: 941574740877c50c6314144db2352accbba6fc2c
Product branch: codex/ghost-dense-pool-partner-2026-12-06
Pull request: https://github.com/14cole/20261028_GRIM/pull/34

A fresh frequency worker can afford its single-polarization solve while lacking room for the other polarization's matrix. On a conductor-dominated regional geometry that forces the worker to traverse the operators a second time. This change prices that optional matrix and the normal admission margin before the worker runs. The existing classifier for geometries where TM requires fresh assembly supplies the eligibility decision. The worker still performs its live memory check before allocating both matrices.

## Scheduling behavior

The scheduler first selects a pool width using the ordinary bookings, CPU limit and shared scratch. For sweeps that save completed fields in the recovery folder, it then calculates whether the largest possible concurrent group of optional and ordinary bookings fits. Testing the largest group covers differing job sizes and completion orders. If that group exceeds the available RAM, all frequencies keep their ordinary bookings. For calls returning results in memory, the calculation is deferred until all remaining frequencies can launch together, and already-retained output and active reservations are deducted first. Eligible workers remain free to use independent assembly on a live memory shortage. The two polarizations retain their own physical matrices and fields.

Eligibility applies to fresh 2D monostatic CPU double-precision Dense work. A Compressed selection, a disk-backed frequency, mixed precision, or a geometry for which the second polarization can already be derived receives no extra reservation. The change adds no GUI option, changes no numerical tolerance and requires no new dependency or binary.

## Local end-to-end checks

On a seven-edge conductor, the specified P1 sweep covered 2.4, 3.4 and 4.4 GHz, yielding 1,741, 2,466 and 3,187 unknowns. Each frequency ran 180 angles and both polarizations, with two assigned CPUs and multiple waves of work. All frequencies were saved by pool workers. In the 6 GiB comparison, the baseline ran 48.7 and 66.7 s. The candidate ran 34.6 and 34.4 s in alternating order. First field moved from 31.3–34.5 to 21.7–23.7 s. Baseline peak process-tree RSS was 769–794 MiB and candidate peak was 939–945 MiB. All three frequencies went from two assembly traversals to one. Maximum relative field difference was 1.33e-15 of the polarization peak.

At 2.58 GiB the original two-worker bookings and two traversals per frequency were preserved, with bit-identical outputs and no retries. A real two-dielectric geometry also retained its original booking. A separate in-memory API run on the same three-frequency input kept the first two dispatched jobs on their ordinary grants and funded the remaining 2.4 GHz job after charging retained outputs. Max difference across the 1,080 complex samples versus the baseline in-memory runner was 1.31e-15. Those API timings are not a throughput benchmark.

See local-linux.zip for the additional certified mixed-frequency conductor measurements and local-in-memory.zip for the no-recovery results. The five new regression tests also exercise a one-byte funding boundary, absent optional metadata, explicit Dense, the distinction between the forecast precision and worker precision, geometry eligibility, disk storage, and results retained between waves. The full GHOST suite on local Linux passed 126 tests.


## Hosted validation on the deployment operating systems

The same committed solver ran on Windows Server 2025 and Ubuntu 24.04 with the shipped native libraries and 126 passing repository tests on each OS. For each cell the harness ran the baseline and candidate on the same VM. Each case had three frequencies, two CPU slots, 180 angles and both polarizations. Linux ran baseline first and Windows ran candidate first. The specified-mesh cases used the mixed-frequency conductor described above. The certified case used the repository airfoil in inches at 2, 3 and 5 GHz. Numbers below come from the complete green validation run. Each timing is a single pair, and timing differences on certified jobs are workload- and host-dependent.

| Platform | Case | Wall seconds, baseline → candidate | Tree RSS GiB, baseline → candidate | Assembly calls per frequency, baseline → candidate | Maximum relative field difference |
|---|---|---:|---:|---|---:|
| Linux | Specified, 6 GiB | 22.8 → 16.4 | 0.86 → 1.09 | 2/2/2 → 1/1/1 | 1.3e-15 |
| Linux | Specified, 2.58 GiB | 18.2 → 17.9 | 0.86 → 0.86 | 2/2/2 → 2/2/2 | 0 |
| Linux | Certified airfoil, 6 GiB | 65.8 → 63.1 | 2.09 → 2.55 | 9/9/9 → 6/6/6 | 0 |
| Windows | Specified, 6 GiB | 19.4 → 13.2 | 0.75 → 0.91 | 2/2/2 → 1/1/1 | 1.4e-15 |
| Windows | Specified, 2.58 GiB | 20.1 → 20.2 | 0.75 → 0.76 | 2/2/2 → 2/2/2 | 0 |
| Windows | Certified airfoil, 6 GiB | 47.2 → 46.9 | 1.85 → 2.33 | 9/9/9 → 6/6/6 | 0 |

All six jobs preserved width, published each frequency in a worker, passed the quality checks and retained the same mesh and certification outcomes. Both tight-budget comparisons kept the ordinary per-worker grants and returned bit-identical fields. Each field metric was recomputed across all 180 complex samples separately per polarization and frequency, relative to the baseline peak for that polarization and frequency. CPU and RAM were controlled through normal worker budgets. The study did not use a physical 32 GB workstation.

The earlier hosted launch lacked a Qt system library on its Ubuntu suite runner. The evidence workflow installed the headless runner's GUI runtime prerequisites and reran all six cases on the same product commit. The product has no new dependency or distribution file. Both existing macOS PR checks also passed.

[Complete Windows and Linux validation](https://github.com/14cole/20261028_GRIM/actions/runs/47718395678)

## Decision and peer review

The scoped implementation is ready for review in PR 34. The mixed-frequency conductor ran faster across all funded comparisons. On the certified airfoil the change saved assembly calls, with little change in wall time and a higher measured peak. For an independent review, exercise mixed-frequency pool widths larger than two and cases where a scratch or Compressed worker shares the pool with an eligible Dense worker. Inspect how output accumulation limits upgrades for the in-memory runner.

Reproduce hosted jobs with the harness in this directory. The hosted archive contains the scored field arrays and per-run machine, memory and timing records. check_hosted.py and checks.json give the extra independent verification of those archives. Local logs, fixtures, raw fields and reproduction scripts are in local-linux.zip and local-in-memory.zip. The product change and tests are in the PR, and all audit artifacts stay on the evidence branch.
