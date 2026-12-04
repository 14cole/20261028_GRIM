# Ordinary Dense disk allocation after a Compressed stall

At 5.25 GiB the stock pentagon failed after 2,264 s, reaching 5.367 GiB before the cubic fallback exhausted the residual workspace on two attempts. TM refused at 5.159 GiB RSS and TE at 5.367 GiB. The integrated Linux product certified the same geometry in 618 s with a 5.016 GiB peak. The integrated Windows job certified in 677 s with a 3.709 GiB working set and 4.096 GiB peak private commit.

All five fresh candidate pentagon jobs at 5.25 GiB certified on Linux or Windows. One Linux repeat entered the 14,568-unknown cubic allocation with 2.045 GiB resident and released idle allocator pages to 0.350 GiB before allocating the system. The result agrees with the 13 GiB same-mesh Dense reference to 1.12e-15 over both 180-angle channels. The 4.95 GiB strip dropped from 1.883 to 0.382 GiB before allocation and its field agrees to 5.68e-16.

At 4.95 GiB the original strip run recorded two ordinary cubic spool refusals at 5.125 and 5.296 GiB RSS. It ultimately failed after 1,228 s with no field. The process tree spent about 87 s over the grant in two intervals. The candidate completed in 500 s with a 4.172 GiB peak, on the original 4,852-panel mesh. This is a measured recovery with a full result and unchanged numerical gates.

## Complete jobs

| Code | Fixture | Grant GiB | Outcome | Wall s | Tree peak GiB | Private commit GiB | TE error | TM error |
|---|---|---:|---|---:|---:|---:|---:|---:|
| PR 31 before ordinary fix | pentagon | 5.25 | refused | 2264 | 5.367 | — | — | — |
| Ordinary guard A | pentagon | 5.25 | certified | 476 | 4.979 | — | 6.45e-16 | 1.12e-15 |
| Ordinary guard B | pentagon | 5.25 | certified | 466 | 4.318 | — | 6.45e-16 | 1.12e-15 |
| Integrated | pentagon | 5.25 | certified | 618 | 5.016 | — | 6.45e-16 | 1.12e-15 |
| Ordinary guard, Windows | pentagon | 5.25 | certified | 802 | 3.714 | 4.096 | 2.81e-14 | 2.82e-14 |
| Integrated, Windows | pentagon | 5.25 | certified | 677 | 3.709 | 4.096 | 2.79e-14 | 2.80e-14 |
| PR 31 before ordinary fix | strip | 4.95 | refused | 1228 | 5.296 | — | — | — |
| Ordinary guard | strip | 4.95 | certified | 500 | 4.172 | — | 1.61e-16 | 5.68e-16 |
| Ordinary guard | strip | 4.00 | refused | 560 | 3.653 | — | — | — |
| Integrated | strip | 4.00 | refused | 559 | 3.649 | — | — | — |
| Ordinary guard | chevron | 6.00 | certified | 254 | 2.342 | — | 1.01e-13 | 5.05e-13 |

## Scope and interpretation

The initial subject is PR 31 at 1f64447. Its ordinary admitted-Dense path is the same as the merge apart from the LinAlgError handler repair, which these baseline cases did not trigger. The development candidate is 17d397d. The integrated subject is 6d716b3. It keeps PR 31’s independently repriced recovery on its original allocation rule. The subsequent 56940a9 change concerns frequency-pool diagnostic aggregation and leaves the measured single-frequency paths unchanged.

The 4.00 GiB strip exercised the independently repriced path. It ended in refusal at the finer mesh and produced no field. The public runner reported the earlier Compressed GMRES stall and the later mesh forecast rejection. The integrated observer saw no ordinary Dense exception to store on this control. The 6 GiB chevron used Compressed for both P2 and P3. Its reference is stock certified Automatic on the same final mesh. The pentagon and strip use 13 GiB references that certified using Dense on the final mesh. Field error is the maximum absolute difference over all 180 monostatic angles, normalized to peak reference magnitude separately per polarization. Every publication matched its reference panel count, node count and polynomial degree.

The observer records allocation and spool decisions and propagates exceptions unchanged. The external sampler reads process-tree RSS every 20 ms. On Windows it also records private commit. Hosted VMs have four logical CPUs (two physical cores), and the requested numerical thread count was four. Linux uses Python 3.13 and Windows the packaged dependencies on Python 3.11. The Linux pentagon literal is 594 bytes, LF, SHA-256 116c110eeff1ec6e792b5303e1a4597cc332dbb1bef4f547a6d54d939be817d6. Converting line endings alone yields the exact 613-byte Windows literal SHA-256 1e6be327c7acd1544e39d85543dfd334de941aa905d92044116cc8504182df6b. Both hosts loaded native GHOST kernels. The last event in each raw log lists observed libraries.

The grant is GHOST’s resource-admission input. OS sampling, allocator variability and scheduling can affect individual peaks, times and outcomes. These data concern electrically large conductor fixtures. Physical 32 GB workstations and macOS were untested. Agreement with Dense measures solver consistency on the final mesh.

## Reproduction

Provider runs 47443278751, 47443669589 and 47444196907 ran the baseline, development candidate and integrated code, respectively. Each results/<case>/ directory includes the literal host settings, run record, process samples and admission events. Every publication includes its complete complex TE and TM arrays. Use a distinct working directory for each job.

```sh
git worktree add --detach product 6d716b3
python audits/codex-2026-12-04/ordinary-dense-physical/run.py pentagon 5.25 automatic
python audits/codex-2026-12-04/ordinary-dense-physical/score_phases.py audits/codex-2026-12-04/ordinary-dense-physical/results
```
