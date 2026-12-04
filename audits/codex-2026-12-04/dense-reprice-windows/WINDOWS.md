# Native Windows check of Dense recovery

All runs used the public certified monostatic entry through run_fresh on independent Windows Server 2025 x64 VMs, each with 2 physical cores, 4 logical CPUs and 16 GiB RAM. Each published result includes 180 complex amplitudes per polarization. DLL names and SHA-256 digests for the shipped near, far and interpolation kernels are in host.json. Wall time and process-tree working set were sampled from a separate process every 50 ms. Product runs also measured private committed bytes. The Dense forecast estimates solver memory. Working set includes resident libraries and runtime, while private commit can also include nonresident pages.

Baseline commit is 5d39208. The completed public-entry jobs used be90297. The final product branch at 5726e79 changes only a test's available-memory fixture. Both revisions have the same backend tree, 6d7597d7378d4195f544766858cac39010ba8747.

| Job / RAM grant | Backend policy | Result | Wall, s | Peak working set, GiB |
|---|---|---|---:|---:|
| Strip +30°, 382 GHz / 5.25 GiB | stock Automatic | raised | 411.2 | 3.297 |
| Same strip / 5.25 GiB | candidate Automatic | certified | 658.8 | 3.679 |
| Same strip / 13 GiB | stock forced Dense reference | certified | 395.0 | 6.805 |
| Chevron, 410 GHz / 6 GiB | stock Automatic | certified | 335.2 | 2.143 |
| Same chevron / 6 GiB | candidate Automatic | certified | 333.7 | 2.144 |

All geometry and solver options match the published Claude fixtures. The positive fixture and success control were selected before seeing the stock results. The stock strip abandoned the original quadratic mesh, tried a finer quadratic mesh and failed on the finer cubic mesh, where its Dense advisory was 7.12 GiB. The chevrons took the same Compressed P2 and P3 steps with zero new admissions. Their mesh fingerprints and all 360 complex amplitudes matched bit for bit.

The Windows full suite passed all 104 tests on be90297, including the GUI tests, using Qt offscreen. The 93 tests on main also passed.

The recovered strip's final mesh contained 4,852 panels. Its coordinate, connectivity and primitive-order fingerprint matches the Windows Dense reference (True). Errors normalized by the reference peak were 0 TE and 1.78e-15 TM. The condition estimate was 10227, the maximum residual was 1.33e-15, and the peak private commit was 3.967 GiB.

| Dense retry | Unknowns | Forecast, GiB | Phase working set, GiB | Phase private commit, GiB | Forecast residual storage |
|---|---:|---:|---:|---:|---|
| P2 | 9,704 | 3.659 | 3.250 | 3.506 | {'TE': 'memory', 'TM': 'memory'} |
| P3 | 14,556 | 4.270 | 3.679 | 3.967 | {'TE': 'disk', 'TM': 'disk'} |

Intermediate revisions 32ee9e1, d927a1e and 2383da4 failed to recover the strip. The public runner attached a local memory reservation that these revisions treated as a worker reservation. Their red trigger assertions and raw traces are retained. The public-entry correction distinguishes those cases. Timings are single native trials on separately provisioned VMs. A physical 32 GB machine was not tested.

The final Windows Actions run is https://github.com/14cole/20261028_GRIM/actions/runs/47399372323. The baseline is https://github.com/14cole/20261028_GRIM/actions/runs/47397577438. MANIFEST.json records every run ID and the SHA-256 digest of each downloaded Actions artifact.

To repeat the scoring, extract WINDOWS_EVIDENCE.zip, run `python unpack_verified.py`, then `python summarize.py`. The full complex fields, mesh fingerprints, external memory samples and suite transcripts are included. The evidence branch's workflow and Python scripts pin all source, solver and fixture inputs for fresh jobs.
