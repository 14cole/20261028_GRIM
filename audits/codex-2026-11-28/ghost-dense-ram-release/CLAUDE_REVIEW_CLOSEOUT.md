# Independent check of Claude’s review of PR 8

**Recommendation.** Merge both reviewed commits at `fd73eb9`. The release can retain its existing Automatic setting. The separate disk-backed Dense batching prototype still needs qualification on a native 32 GB Windows machine. [PR 8](https://github.com/14cole/20261028_GRIM/pull/8) · [Claude’s pinned review, scripts and results](https://github.com/14cole/20261028_GRIM/tree/9d8b9aa3c848d5d538c6390abab2b7f22d467e7d/audits/claude-2026-11-28/dense-ram-review)

## What reproduced

We matched all 51 public-solve NPZ archives to their pinned Git blob IDs and compared their numeric contents independently. Claude exercised 17 cases each on baseline `f6e43cf`, the first commit `b889ef6`, and the combined candidate `fd73eb9`. Each revision produced 148,820 finite numeric values across the saved sample columns and the numeric members decoded from 20 GRIM exports. The arrays matched byte-for-byte across revisions. Using incidence, frequency and observation angle we also associated each of the **11,034 complex exported amplitudes** with its returned sample. Their real and imaginary components are already included in the total.

We then ran Claude’s original Dense-factor cases on the baseline and candidate under **NumPy 2.3.5**. Claude had used **2.4.6**. Each version returned 440 results and refused 67, with identical decisions across hosts and all 880 solution and relative-residual arrays byte-identical **between revisions on each host**. Different numerical stacks can return different low bits. We used all arrays in memory and retained their byte hashes instead of saving almost 800 MiB per arm. All numerical event counters, failure messages and input-mutation checks matched across revisions on this host. Claude’s published first-commit-only factor archive was an earlier subset of 199 cases. The full 507-case equivalence claim is for main versus final.

The deliberately singular, duplicate-column factor test is worth interpreting correctly. The low-level factor can return a solution with a very large reported relative residual. Both revisions did so, and the public quality gate rejects that residual. Agreement of the factor tests does not by itself certify the accuracy of a singular problem. The isolated 23,936 × 180 reporting check also reproduced **65.75 → 1.96 MiB** in traced temporary memory. This is one operation on arrays of that shape. No full 23,936-unknown Dense timing was needed for that comparison.

## Fresh whole-process memory measurements

We reran Claude’s unmodified fresh-process job on the 4 GHz bean geometry, shuffled through 360 monostatic directions in both polarizations. On our Linux host the following are medians of two processes per revision and size. Claude used three per revision on a different Linux host. Every successful fresh run reproduced all 9,722 numeric values, including the real and imaginary components of 720 exported amplitudes, byte-for-byte against our local main reference. The largest cross-host amplitude difference on the two runs was 1.02e−12 of channel peak.

| Unknowns per polarization | Local main → candidate peak RSS | Local saving | Claude's main → candidate saving |
|---|---:|---:|---:|
| 3,072 | 480.18 → 459.29 MiB | 20.89 MiB (4.35%) | 25.59 MiB (5.50%) |
| 6,144, disk-backed residuals | 808.39 → 772.61 MiB | 35.78 MiB (4.43%) | 37.63 MiB (4.56%) |

At 3,072 unknowns, the first commit alone sat between the two endpoints in both repetitions, at 465.25 and 471.15 MiB. In four further runs with a local **768 MiB process virtual-address ceiling**, main twice failed to allocate a 12 MiB array. The candidate completed twice and both exports matched unrestricted main. This ceiling measures address space, a different quantity from the resident-memory figures in the table. The large-job runs on this host used separate CPU cores and overlapped in time. We use them for per-process peak memory and field comparisons.

We verified the 48 individual memory and address-limit records from Claude’s host, including the published memory ranges and the mixed one-of-two outcome at 0.712 GiB. All 31 successful memory/limit output archives have the same Git blob ID as the uncontrolled reference for their respective case. Different interpreter, machine, NumPy and allocator configurations produce different absolute process sizes. Neither investigation resolves a repeatable solve-time gain. These savings concern the measured homogeneous lossy dielectric jobs.

## Ownership and release scope

All six fresh P1/P2/P3 ownership tests on baseline and candidate reproduced the distinction Claude identified. Ordinary callers can still edit their own arrays without changing a later projection. Normal writes through the solver’s restricted array or its two borrowed views are refused. Deliberately resetting the owning NumPy array’s writeable flag and doubling a derivative column changed the corresponding projection by 4.73%, 8.82% and 38.55%. Only the internal monostatic homogeneous-dielectric path requests this frozen array. Its current consumers do not reset the flag, it is absent from public results, and the temporary slot is cleared after use. A future solver change that needs writable data must obtain its own copy before mutation. The behavior reproduces on both numerical stacks and calls for no new production copy or change to this PR.

The original evidence also includes the independently checked, mesh-certified 15 GHz airfoil sweep on baseline and candidate. Claude did not rerun that case. Neither host ran the native Windows batching comparison. The reviewed production commits introduce no user preference and require no new native library. No further model-to-model review is needed for these two changes. [Initial handoff and Windows runner](HANDOFF.md) · [Replay scripts, numerical checks and fresh results](CLAUDE_REVIEW_REPLAY.zip)

The replay archive SHA-256 is `3f0aa74a80a68e0ae7516e32bf008666128988f4c14dce396e605e0ace53ffa3`.
