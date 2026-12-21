# G2D-0053 · Native Windows spawn and progress shutdown

**Pass for the authorized synthetic tests. Keep PR 79 and scheduling on hold.** All 10 test invocations passed across five fresh Windows interpreters. The ten two-worker pools delivered **20 of 20 expected results**. All five listener-enabled pools left both counters at 999. All 20 pool workers exited during their own shutdown call. The Windows Job Object was empty before the guard closed in every run. No failures, skips, timeouts, forced exits or retries occurred.

Windows owner · 21 December 2026 UTC · [Assignment](https://github.com/14cole/20261028_GRIM/blob/9443b716b9dd73641fa36e2070007c58f55b52fb/orchestration/assignments/G2D-0053-v001.json) · [Scope](https://github.com/14cole/20261028_GRIM/blob/9443b716b9dd73641fa36e2070007c58f55b52fb/orchestration/CYCLE.md) · [Acknowledgement](https://github.com/14cole/20261028_GRIM/blob/9443b716b9dd73641fa36e2070007c58f55b52fb/orchestration/progress/windows/G2D-0053-v001-001.json) · [Sanitized measurements](G2D-0053-v001-runs.json)

## What ran

Run 1 executed all six tests in [the reviewed file](https://github.com/14cole/20261028_GRIM/blob/3769283ac2234fd4497ab18578458f3d67334556/tools/GHOST/tests/test_frequency_progress.py) once. Runs 2–5 executed only `SpawnProgressTests.test_spawned_burst_without_polling_during_work`, once per interpreter. The test used native `spawn` and two new pools per interpreter, listener on first and off second. Each pool received two jobs with IDs 0 and 1. The test waited up to 30 seconds per future and checked both returned IDs in submission order before calling `_close`. A 120-second outer deadline covered each interpreter from before process creation through cleanup.

In the enabled branch, each job made 50,000 progress updates plus one final update to its own unsigned 16-bit slot. The parent first read the two counter values after the pool shut down. The cap of 999 reserves final credit for a returned result. In the disabled branch the parent supplied no array or slot and each job checked that the worker had no progress channel. A passing burst does not identify which worker executed each job.

| Run | Test cases passed | Skipped | On IDs | On counters | Off IDs | Off array | Exit | Timeout | Survivors |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 6/6 | 0 | `[0,1]` | `[999,999]` | `[0,1]` | none | 0 | no | 0 |
| 2 | 1/1 | 0 | `[0,1]` | `[999,999]` | `[0,1]` | none | 0 | no | 0 |
| 3 | 1/1 | 0 | `[0,1]` | `[999,999]` | `[0,1]` | none | 0 | no | 0 |
| 4 | 1/1 | 0 | `[0,1]` | `[999,999]` | `[0,1]` | none | 0 | no | 0 |
| 5 | 1/1 | 0 | `[0,1]` | `[999,999]` | `[0,1]` | none | 0 | no | 0 |

The five additional cases in run 1 checked the bounded latest value, deferred work receiving no completion credit, absence of a listener, preservation of a callback error and slot reuse with completion. The first used real shared counters. The other four used a controlled executor and futures. The expected callback exception and simulated memory deferral were handled as asserted. There were zero unexpected exceptions, expected failures or unexpected successes.

## Process return and cleanup

All timestamps below are UTC on 2026-12-21, truncated to microseconds. Start precedes process creation. Windows `GetProcessTimes` supplied the interpreter and last member exit times. The empty check was the final accounting read inside the Job Object. Cleanup done includes release of observation handles.

| Run | Start UTC | Interpreter exit | Last exit | Job empty check | Cleanup done |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1 | 22:42:44.806613 | 22:42:49.620814 | 22:42:49.622291 | 22:42:49.630651 | 22:42:49.631277 |
| 2 | 22:44:31.684628 | 22:44:36.292513 | 22:44:36.293942 | 22:44:36.301822 | 22:44:36.302930 |
| 3 | 22:44:45.538260 | 22:44:50.281049 | 22:44:50.282464 | 22:44:50.285958 | 22:44:50.286888 |
| 4 | 22:44:58.517122 | 22:45:03.199472 | 22:45:03.200898 | 22:45:03.211530 | 22:45:03.212460 |
| 5 | 22:45:10.518029 | 22:45:15.157716 | 22:45:15.159088 | 22:45:15.170100 | 22:45:15.171104 |

| Run | Unit tests s | Close on ms | Close off ms | Exit observed s | Cleanup ms | Total s | Samples |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 3.414 | 25.6504 | 29.1675 | 4.8240569 | 0.6376 | 4.8246945 | 457 |
| 2 | 3.263 | 30.1354 | 25.8700 | 4.6172024 | 1.1287 | 4.6183311 | 436 |
| 3 | 3.370 | 24.9088 | 31.5865 | 4.7477069 | 0.9516 | 4.7486585 | 449 |
| 4 | 3.340 | 25.7074 | 25.6205 | 4.6944231 | 0.9444 | 4.6953675 | 444 |
| 5 | 3.282 | 28.5657 | 26.0288 | 4.6520851 | 1.0194 | 4.6531045 | 441 |

Unit test seconds are the runner's printed times. Close spans entry to return in `_close`, including observer overhead. Exit observed runs from launch start to detection of the interpreter's return. Cleanup spans detection to final handle release. Total is their sum on the monotonic clock, including startup, imports, process exit and observation. Wall-clock process exit and the next supervisor poll are distinct events. Polling targeted 10 ms. These timings document the deadline checks and do not measure solver performance.

- Each pool entered shutdown with `failed=False` after its ID assertion. The earliest worker exit was 20.7943 ms after its corresponding close entry. The smallest interval from the last worker exit to its close return was 3.4696 ms. Every enabled counter assertion followed that return.
- Each Windows Job Object counted 11 processes including the controller and four pool workers. All 55 handles showed membership, signaled termination and exit code zero. The supervisor checked exit state on both sides of guard closure. Active counts and member lists were empty both when the supervisor observed return and immediately before guard closure. No process was terminated by a job limit. Neither a worker nor the controller required intervention.
- Run 1 recorded the four pool identities and controller identity from the test and supervisor. It did not collect executable names for the other six members. To investigate that count, runs 2–5 also queried executable names using the supervisor's existing read handles. Each recorded five Python processes, five `cmd.exe` processes and one `conhost.exe`. The console host exited 1.3715–1.4290 ms after the controller and before the return poll in these four runs. Run 1's last member exited 1.4769 ms after the controller. Its identity is unconfirmed. No command lines were collected.
- Minimum sampled free RAM was 16,077 MiB. Minimum system commit headroom was 14,239 MiB. Both exceeded the guard's 512 MiB in-run reserve. These are system headroom observations.

## Inputs and verification method

| Input | Revision or SHA-256 |
| --- | --- |
| Main at verification | [`9031e3af37857db4cd78c330b57722d0f03885a4`](https://github.com/14cole/20261028_GRIM/commit/9031e3af37857db4cd78c330b57722d0f03885a4) |
| PR 79 export | [`8c343ea738e8a641ecd64e946611808c2e3b58e6`](https://github.com/14cole/20261028_GRIM/commit/8c343ea738e8a641ecd64e946611808c2e3b58e6) |
| Original GHOST tree | `6bb8d9628802c1c5a19d7f43d8182fc0013b3452` |
| Repair revision | [`3769283ac2234fd4497ab18578458f3d67334556`](https://github.com/14cole/20261028_GRIM/commit/3769283ac2234fd4497ab18578458f3d67334556) |
| [Reviewed patch](https://github.com/14cole/20261028_GRIM/blob/628b18ba32b607d3b5a12a696e147abfee880c05/frequency-progress.patch) source | [`628b18ba32b607d3b5a12a696e147abfee880c05`](https://github.com/14cole/20261028_GRIM/commit/628b18ba32b607d3b5a12a696e147abfee880c05) |
| Patch bytes | `34ddc380b97cbcdfbf73b00357a5bbbb3825c10053b7222fcbb078c78043d85c` |
| Patched frequency sweep | `9a45c9a75f7df3e52a24fc8a88bea09e35c602cde75132b55c22d0ec24065048` |
| Test module | `60c46f0b09fb5f19eae13525b10c809c6537452cf288aacb99b35eae3070db1c` |
| All 337 overlaid files | `0fe31c6b8fe52b2aab8d51b1d0bde7b6764d393fe3527759796fc1ced45f051c` |
| [Unchanged containment helper](https://github.com/14cole/20261028_GRIM/blob/9443b716b9dd73641fa36e2070007c58f55b52fb/orchestration/tools/bench/host.py) | `5afce6d89eb0433174f556a0ee2a021ca4d393e45efe9f823fb105eff909a31d` |
| [Measurement JSON](G2D-0053-v001-runs.json) | `e20a43f76d9ef4ddabedb76b9b9658b400d076b1b78d02ee9a0d8d2850c659e2` |

1. I checked the live task, dependencies, PR head, main and release instructions before launch. I reviewed the source and matched the patch to the repair diff. I exported 336 tracked files from `tools/GHOST` in a fresh private directory and applied only `frequency-progress.patch`. The patch changes the sweep and adds the test. I independently reconstructed both files and checked all 337 hashes before and after each interpreter. The export digest covers a compact, key-sorted JSON object mapping relative POSIX paths under `tools/GHOST` to lowercase file SHA-256 values.
2. The existing environment was Windows 11 x64 build 26300.10251, CPython 3.13.18 x64, NumPy 2.4.6, SciPy 1.17.1 and psutil 7.2.2. The AMD Ryzen 7 9800X3D had 8 physical cores, 16 logical processors and 31,849 MiB RAM. The power plan was Balanced. Each test interpreter used `-I -B`, private temporary storage and one thread each for OpenMP, OpenBLAS and MKL. The supervisor used CPython's direct Windows virtual-environment launch convention to place the actual interpreter behind the stdin barrier.
3. The unchanged `host.containment` guard attached a kill-on-close Windows Job Object. Before releasing the barrier the supervisor confirmed membership, one active process and flag `0x2000`. It queried job accounting and process handles while the test ran. The controller observed only its own burst test's assertion arguments and shutdown boundaries with `sys.setprofile`. It recorded the already materialized lists and pool process IDs, left workers uninstrumented and never polled shared progress. No product or test source was edited for observation.
4. For a read-only review, verify the JSON digest above. Its test indices start at one. For each listener branch check the ID assertion, close entry and close return in that order. For the enabled branch also check the subsequent counter assertion. Match the two worker rows by role to the branch and bound each Windows exit by the two UTC close offsets. Compare the last member exit with the active check and guard release. Use the monotonic offsets for elapsed time. The JSON includes digests of the retained private records and the prior seal for each run. The raw logs remain local.

## Interpretation and decision

The [G2D-0047 review](https://github.com/14cole/20261028_GRIM/blob/731e18812d03deb02f53a83f43c04583a092df3c/orchestration/evidence/records/claude/G2D-0047-v001-review.md) left native Windows shared-counter inheritance unobserved. The [G2D-0048 pilot](https://github.com/14cole/20261028_GRIM/blob/11f5f4e8ea12e19732e73684c1b1998e56270de3/orchestration/evidence/records/windows/G2D-0048-v001-report.md) exercised one actual solve with no listener. Its [review](https://github.com/14cole/20261028_GRIM/blob/3aed91326272d6dc92bc78d3d613c74f159d3a8b/orchestration/evidence/records/claude/G2D-0048-v001-review.md) and [closure](https://github.com/14cole/20261028_GRIM/blob/9443b716b9dd73641fa36e2070007c58f55b52fb/orchestration/progress/cloud/G2D-0048-v001-005.json) identified the missing Windows spawn check. These tests show that the two enabled slots were visible after shutdown in this workload even though the parent waited for both results first. The disabled branch completed without a progress channel.

**Recommend accepting this narrow observation for Cloud review.** This assignment ran no physical solve or GUI. These synthetic checks cannot establish physical accuracy, failure probability, throughput or behavior during a real callback failure, cancellation, worker loss or sequential fallback. The inherited display issue after worker loss, including backward progress and premature completion, remains open. There was no unpatched Windows comparison in this assignment.

Keep the [original B3 timeout](https://github.com/14cole/20261028_GRIM/blob/27dbfe6e06a1526de91f354421de9ff6e5cd96b9/orchestration/evidence/records/windows/G2D-0006-v001-report.md) recorded, A3 unmatched, G2D-0006 blocked, G2D-0024 waiting and all 26 deferred settings held. The 346 prior pilot files and 923 earlier campaign and witness records matched their original hashes before and after this work. No solver thresholds, resource forecasts or defaults changed. Integration and further scheduling require separate authorization.
