# Issue 27. Why two Compressed workers handed their frequencies back to the parent

Repository `14cole/20261028_GRIM`. Production baseline `36cbcfe`. Claude's audit and patches are at `b179bce` on `claude/stoic-johnson-3i6k4f`. The reviewed implementation is `2540a9e` on `codex/ghost-compressed-tile-heap-release-2026-12-03`.

**Recommendation. Integrate the allocator release in 2540a9e. Keep the existing per-tile storage check. Discard the proposed sampled early refusal.** Both frequencies in the original Linux case could publish within their bookings. The first polarization had freed its tiles, but the allocator kept those pages resident. The second polarization's admission counted the pages against its available storage. Asking the allocator to return unused pages and then measuring residency again resolved the failure.

## Replaying the workers

The ring has 5,184 panels and 10,368 unknowns. Each frequency has 180 monostatic angles and both polarizations. The worker booking was 3,697,176,960 bytes (3.443264 GiB). We ran Claude's four worker commands against a clean export of main, then separately ran the public witness with the actual patch applied and with the release candidate. Wall times below are observations from different machines and do not define a speed ratio.

| Linux replay | Actual CPU grant | Outcome | Second operator's storage cap |
|---|---:|---|---:|
| Stock, 3.0 GHz | 1 | First polarization solved. Second refused after 11,182 of 16,384 tiles. | 1,174,205,824 B |
| Stock, 3.06 GHz | 1 | First solved. Second refused after 11,188 tiles. | 1,174,832,512 B |
| Stock with diagnostic probe, 3.0 GHz | 1 | First solved. Second refused after 11,186 tiles. | 1,174,553,984 B |
| Stock with diagnostic trim, 3.06 GHz | 1 | Both published. Actual second operator 1,719,682,048 B. | 2,991,764,864 B |
| Public witness, exact Claude patch, 3.0 GHz | 2 | Both published in 406.81 s. Peak process tree 2.099 GiB. | Cap uninstrumented |
| Public witness, 2540a9e, 3.0 GHz | 2 | Both published in 418.47 s. Peak process tree 2.100 GiB. | Cap uninstrumented |

In the 3.0 GHz probe, no tile operator was live and glibc reported 1,863,242,096 freed bytes. Python garbage collection left RSS at 2,045,255,680 bytes. In the separate 3.06 GHz run, trimming took 66 ms and RSS fell from 2,045,550,592 to 182,460,416 bytes. That run agreed with serial Dense to 2.36e-14 TE and 1.76e-14 TM of channel peak. Our stand-alone heap demonstration on a second Linux installation fell from 1,664.3 MiB after deletion and collection to 23.2 MiB after trim.

The public witness used the actual two-CPU grant from the issue. All 360 complex samples at 3.0 GHz from the reviewed implementation were bit-identical to the exact Claude patch. The maximum difference from the independent serial Dense solve on the same mesh was 1.97e-15 TE and 7.32e-15 TM. The release candidate's largest reported residual was 1.41e-14. Its process RSS dropped from 2,219,003,904 bytes to 177,442,816 bytes across the polarization transition. The first operator's recorded size of 1,721,257,984 bytes includes 1,331,200 bytes above the dense complex array payload.

## Independent reading of Claude's original sweeps

We rescored the complex arrays for all 18 runs. Each had two saved outputs and passed the discrete-system quality gate. We identified the publisher from the recovery callback. Receiving `None` meant a worker had already saved the result. A parent retry supplied its result to that callback. Frequency execution mode by itself cannot establish that a worker produced a field.

| Original run | Two-frequency wall | First field | Publisher |
|---|---:|---:|---|
| Ring, stock pooled Compressed | 789 s | 517 s | Parent for both |
| Ring, trim only | 312 s | 312 s | Workers for both |
| Ring, decline only | 727 s | 458 s | Parent for both |
| Ring, serial Compressed | 525 s | 261 s | Parent for both |
| Spiral, stock pooled Compressed | 749 s | 492 s | Parent for both |
| Spiral, trim and decline | 286 s | 284 s | Workers for both |
| Spiral, serial Compressed | 538 s | 277 s | Parent for both |

On these large fixtures the patched arrays in Claude's archive exactly match serial Compressed. In the small S-film control they exactly match stock **pooled** Compressed and differ from stock **serial** Compressed by at most 3.31e-15 of peak. The largest same-mesh difference from Dense anywhere in the archive was 1.54e-13. Claude's archive contains a trim-only ring run and a combined-patch spiral run. The fresh comparison below isolates trim on the spiral. These are fixed P1 meshes. The comparisons measure computation on a shared mesh and do not establish physical mesh error.

## Fresh complete two-frequency sweeps

We started fresh processes with only the geometry files present, ran Claude's requested ring, spiral and two-worker control groups, and compared each of their 720 complex samples with fresh serial Dense fields on the identical mesh. We also ran the missing trim-only spiral and the separate Dense reference for the small control. Hosted Linux exposed two physical cores and four logical CPUs. GHOST granted one physical CPU per worker on these VMs. Sweep wall time includes worker attempts, parent retries and publication. Comparisons of timing between methods use the same host and shape.

| Hosted Linux case | Stock pooled | Trim only | Both patches | Stock sequential Compressed | Serial Automatic (Dense) |
|---|---:|---:|---:|---:|---:|
| Ring, 3.0 and 3.06 GHz | 637.2 s | 243.0 s | 243.5 s | 412.3 s | 118.9 s |
| Spiral, 9.0 and 9.18 GHz | 678.0 s | 255.9 s | 258.8 s | 456.2 s | 126.1 s |

On the ring, stock admitted two workers but both frequencies were retried and published in the parent. Trim alone allowed both workers to publish and cut the complete sweep by 61.9%. First field arrived at 242.09 s compared with 426.13 s on stock. Tree RSS peaked at 4.31 GiB against a 9 GiB solve budget. Both frequencies agreed with fresh Dense within 1.29e-14 of peak and with fresh serial Compressed within 3.02e-15. The early-decline patch on its own took 570.81 s and still sent both frequencies back to the parent. The first field from sequential Compressed was available at 206.19 s, earlier than the repaired pool's first field.

On the spiral, both stock workers deferred and the parent produced both fields. Trim alone let the workers publish both, brought the first field forward from 448.7 to 254.2 s, and used 4.32 GiB peak process-tree RSS with a 9 GiB solve budget. Maximum error from fresh serial Dense was 1.54e-13. On our host the patched spiral agreed with serial Compressed to 1.36e-15 of peak. On Claude's host the corresponding combined-patch run had bit-identical fields. The measurements support the same numerical conclusion at roundoff scale.

**Complete sweep on the product candidate.** As a separate check we ran `2540a9e` through the normal two-frequency entry point on a four-core Linux grant. The planner gave each worker the original two CPUs and 3.443264 GiB, with a peak pool reservation of 7.8865 GiB under the 9 GiB solve budget. Each worker saved its own frequency with both polarizations. The 3.0 and 3.06 GHz fields became available at 445.53 and 446.63 s, the job finished in 447.27 s, and peak tree RSS was 4.210 GiB. All 720 complex samples were bit-identical after reopening the two saved outputs. They agreed with the original independent serial Dense fields within 1.29e-14 of channel peak and with Claude's serial Compressed fields within 2.47e-15. The largest discrete residual was 1.41e-14. This run was on a different machine from the hosted comparison above.

## Why the second proposed patch should be dropped

The optional guard treats `2 × sampled operator size − sampled upper allowance` as a minimum storage requirement. The sample can land on unusually expensive blocks. We used the shipping sampler and builder on a reproducible symmetric positive-definite matrix. The sampler inspected 16 of 256 blocks. The proposed minimum was 26,444,288 bytes at a cap of 25,559,552. The builder successfully retained all 256 blocks in 24,674,816 bytes. The rule would reject a storage operation that fits. This synthetic matrix tests the sampling contract.

We also reproduced a false operator refusal on an actual GHOST geometry. This fixture consists of 64 parallel dielectric sheets and four detached strips (1,980 P1 panels, 2,048 unknowns), using the shipping native integrator, TM, 256-wide tiles and a 16 MiB storage cap. The sample gave a minimum of 17,229,670 bytes against a cap of 16,777,216 bytes. Stock GHOST built all 64 tiles in 14,352,640 bytes. With the optional patch it refused before assembly. We drove the existing fallback via the opt-in `verified_cur` setting. The inverse's leaves alone would need more than the remaining 2.31 MiB on this fixture. This disproves the proposed minimum for building the operator. A loss of a complete solve under the default settings was not demonstrated.

The original ring's operator was almost entirely dense, which explains the good sample prediction there. The accuracy of an estimate on that ring cannot justify using it as a hard refusal in general. Admission still accounts for actual residency and retained worker allocations, and storage still enforces the cap as each tile is built.

## Platform behavior and tests

The candidate resolves the optional allocator function once, including the unavailable result. On Linux where the function is available, it collects unreachable objects and asks the allocator to return unused pages. It then runs the existing admission logic on the memory the process actually occupies. Windows and macOS skip the helper. Claude's literal patch also performs a Python garbage collection where the allocator function is absent.

In a Linux test with 128 live tile arrays interleaved among freed ones, every live array preserved its contents. With jemalloc preloaded and long page decay, the glibc symbol remained visible but returned no pages. The planner continued to charge observed residency. An installation cannot assume that finding the symbol frees a particular number of bytes.

Full GHOST test discovery passed 86 tests with zero skipped on both Ubuntu and Windows using the reviewed product tree and the native libraries. Two new tests cover allocator availability, accounting for live worker resources and refusal when workspace still cannot fit. The candidate changes Python admission handling and uses the bundled native numerical kernels. No physical 32 GB desktop or macOS numerical run was included.

On Windows Server 2025 the original ring **already published on stock**. At 3.0 GHz the stock and literal-patch workers took 310.42 and 309.97 s, respectively. All 360 complex samples were identical, with maximum differences of 2.26e-14 TE and 1.31e-14 TM from the archived Dense result. Stock working set at second admission was 142.32 MiB, private memory was 293.59 MiB, and the residency adjustment was zero. The second operator had the full 2,998,478,208-byte allowance in both runs. Peak working set was 2.11/2.09 GiB and peak private memory 2.27/2.26 GiB.

The unmodified public witness requires four usable physical cores. It stopped at that prerequisite on the Windows host (two physical, four logical). We recorded the host's true one-CPU-per-worker plan, then replayed one real worker with the original two-CPU booking. This provides a numerical Windows comparison at the right booking. Actual two-worker pooling on Windows was exercised separately by the smaller control. The control's first stock run, trim-only run, and second stock run took 45.36, 42.98, and 42.57 s, with bit-identical fields across patched and stock pools. The Linux equivalents were 35.64, 34.69, and 34.39 s. The two measurements on stock bracket the trim-only result on each host.

## Integration and next objective

The change applies when Compressed falls back to storing its matrix in tiles. Users keep their current settings and CPU/RAM reservations. Automatic can already choose in-memory Dense for these magnetic films when the machine can fund it. The benefit here is recovering otherwise discarded work on the affected Compressed path. There is no basis in these measurements to change backend rankings or raise memory limits.

The release candidate and the evidence live on separate branches. The original witness, the two-frequency ring sweep and the full suite provide regression checks for integration. A useful small follow-up is to record how many frequencies a pool deferred for memory in the sweep summary. The current summary can show zero lost workers even when both computations ended at the tile cap and the parent repeated them. The existing recovery callbacks distinguish these outcomes in the research results.

## Evidence and reproduction

- Clean setup, full sweep commands, extra controls and public witness: `REPRODUCE.md`.
- Independent array comparison with the 18 archived sweeps: `rescore_archive.py`, `results/rescored-claude.json`.
- Fresh literal Linux worker traces and the successful field file: `ff3e6db`, `audits/codex-2026-12-03/issue27-literal-linux-replays/`. Actions run `47026027943`.
- Full Linux and Windows sweep procedures, per-frequency error scores, native library manifests and per-run timings: `aea5c2c`, `audits/codex-2026-12-03/issue27-hosted/RESULTS.md` and adjacent `FRESH_SCALARS.json`. Actions runs `47027389308` and `47028736400` completed successfully.
- Full two-frequency Linux run on the product candidate: `results/sweep-release-ring/`.
- Fresh Linux public witness observations: `results/witness-claude/` and `results/witness-release/`.
- Sample-bound counterexample: `sample_cap_counterexample.py`, `results/sample-cap-counterexample.json`. Allocator tests: `allocator_probe.py`, `results/allocator-*.jsonl`.
- Physical sheet fixture, production fallback comparison and reproduction commands: `real_geometry_counterexample.py`, `results/real-geometry*.json`.
- Full Linux and Windows test logs with native library manifests: `c14d38e`, `audits/codex-2026-12-03/tile-heap-native-validation/results/`. Actions run `47028023844`.
