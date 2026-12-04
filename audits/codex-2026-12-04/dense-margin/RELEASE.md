# Preallocation guard on the public GHOST solve

The earlier public Dense recovery at be90297 reached 4.18906 GiB on a 4.00 GiB grant during a newly admitted finer quadratic regional solve. The Linux acceptance checks below use exactly the same public certified Automatic entry, literal 382 GHz strip, 180 monostatic angles and both polarizations. Each result includes earlier failed attempts. The external observer sampled tree RSS every 20 ms. Linux independently tracked peak solver-process RSS in the kernel.

| Subject | Grant GiB | Outcome | Wall s | Tree peak GiB | Linux high water GiB | Worst error vs funded Dense |
|---|---:|---|---:|---:|---:|---:|
| dd04f00 | 4.00 | refused | 418 | 3.63457 | 3.63430 | no field |
| dd04f00 | 5.25 | certified | 365 | 5.08972 | 5.08947 | 2.96e-14 |
| 92096b3 | 4.00 | refused | 412 | 3.61491 | 3.61474 | no field |
| 92096b3 | 5.25 | certified | 589 | 4.86302 | 4.86296 | 1.83e-14 |
| 1f64447 | 4.00 | refused | 400 | 3.62714 | 3.62708 | no field |
| 1f64447 | 5.25 | certified | 580 | 4.98592 | 4.98556 | 1.83e-14 |

## The 4.00 GiB boundary

On the release tip 1f64447, hierarchical GMRES stalled, the original quadratic was admitted and solved, and the unaffordable cubic was refused. On the finer family the controller again admitted the 13,384-unknown quadratic at a 3.86068 GiB forecast. At this point allocating its first matrix costs 2.66927 GiB. The first live charge of 4.24603 GiB failed. The existing allocator release reduced the raw projection to 3.10202 GiB. The ledger then charged 3.13870 GiB, which also covers the modeled baseline. The job's externally observed maximum was 3.62714 GiB and the ultimate unaffordable mesh was refused. The record substantiates both passes of the guard. This case genuinely exercised the allocation that overran before.

## Funded control and storage

The release's 5.25 GiB job gave the following observed current-mesh first-matrix decisions, in GiB, in execution order.
8/P2/TE 2.52460 (admitted) / 8/P3/TE 4.97195 (admitted)

The final mesh and stored complex fields were compared to a stock, 13 GiB, Dense run with the same 4,852 cubic panels and 14,556 unknowns. The maximum discrepancies across 180 angles were 5.8422455336607355e-16 TE and 1.8328439003305387e-14 TM. Scores use max |F − Fref| / max |Fref| separately for each polarization.

At 4 GiB the whole-process experiment dd04f00 first projected 4.2655 GiB and rejected it. After heap release it projected 3.1334 GiB and admitted the allocation. The request-owned experiment 92096b3 similarly rejected 4.25929 GiB and admitted 3.13870 GiB. Its raw projection after release was 3.06859 GiB. The temporary process baseline on these fresh workers was fully included in the priced baseline, so external raw RSS and the independently attributed RSS agree for these frames. A long-lived GUI with a large pre-existing resident footprint is outside this empirical test. The 4.95 GiB ordinary pre-admitted path produced an over-grant outcome on the earlier control. This particular guard executes only on freshly repriced regional allocations.

## Reproduction and limits

One fresh job per displayed row on hosted Linux, four explicitly allocated assembly threads, no injected failures. Hardware varies among runner VMs. Timings show the cost of finishing or refusing each job and do not estimate a general speedup. The separate funded reference is identified by its cubic topology and coordinate hash in reference.mesh.jsonl. Each publication has an archive of both complex fields, timestamped channel and spool operations, all guard/load decision receipts and complete RSS samples. Run identifiers, subject hashes and archive digest are in RELEASE_ARCHIVE.json. Scripts, fixed criteria and permitted settings are in GUARD_TEST.md, OWNED_TEST.md and RELEASE_TEST.md on this evidence branch. Prior controls and the newly admitted failure are recorded on codex/ghost-dense-reprice-margin-2026-12-04 at d1a336d and codex/ghost-dense-reprice-finer-boundary-2026-12-04 at d7573e8, respectively.
