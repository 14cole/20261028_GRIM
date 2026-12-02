# Desktop and unattended CPU allocation

Product branch `codex/ghost-desktop-cpu-budget-2026-12-02`, PR 19. Shipping baseline `3fef600ca1c6a9c038eba3db43dce4c4ec3342d4`. Final implementation `63623b730360660df0e0c9bfd77e9a87a16d0834`.

## Policy

The Solver tab budgets one fewer logical CPU than the process is allowed to use, with a floor of one. The same allowance reaches preflight, parallel worker planning, single-frequency solves and parent retries. Fresh headless Python and unattended local/Slurm drivers can use the whole allocated CPU budget. The fresh 2-D monostatic scheduler can start more than four independent frequencies, subject to RAM for the interpreters and frequency solves, the amount of work, and the CPU grants. Small sweeps can still run serially. Dense and Compressed retain their per-kernel threading and accuracy decisions. When the width exceeds the physical-core count, jobs get one thread each. Fewer workers may get larger physical-core thread grants.

Logical CPU counts respect the process affinity, Slurm allocation, inherited per-job grants and Linux cgroup CPU bandwidth. Reserving one slot leaves scheduling capacity; the OS decides where threads run. Windows Python process pools can wait on up to 61 worker processes. The overall CPU budget can exceed 61 when work inside each process uses several threads. BoR Automatic still has at most two frequency workers; the desktop bistatic path runs one frequency at a time.

On a large CPU allocation, the scheduler first prices the widest plausible pool. If it cannot fit, it checks smaller widths using a bounded search, then uses a width whose complete forecast passed. Different per-solve thread grants and changing selected backends can produce isolated feasible widths that this search misses. Every accepted width is checked directly. Run-completion time and actual RAM use on large physical workstations will vary by geometry.

## Checks

All 41 checked-in GHOST tests passed on Linux. They cover the one-CPU floor, interactive versus headless grants, a host with more than four slots, SMT, inherited grants, parent retries, CPU quotas, memory admission, startup costs, canceling during planning, and the Windows process boundary. The normal local 2-D batch runner additionally ran six fresh frequencies at 0.08–0.13 GHz on a PEC square under a two-CPU Slurm allowance, with two concurrent one-thread workers, six complete outputs and finite complex fields.

A controlled 128-CPU planner case supplies 80 independent 8 GiB frequencies and 32 GiB of total RAM. Three workers fit after their interpreter overhead is reserved. The planner found that width in seven passes. A cheap 80-frequency control took one forecast pass before selecting serial execution. These are functional planner tests; the high CPU count was modeled.

## Numerical method

The full Linux sweep used the repository's airfoil.geo in inches, production Qt Solver tab, Automatic backend and mesh, Standard target, both polarizations and 181 angles from −90 to +90 degrees. The same settings were used for the shorter 1–4 GHz Windows and Linux runs. Fresh exports preserve the complex fields for every angle, frequency and polarization. Agreement is the maximum complex-field difference normalized by the shipping peak independently for each frequency and polarization. The run verifies axes, selected backend, certified mesh, process grants, live worker events and peak process-tree RSS. Summed RSS can count shared pages more than once.

The balanced Windows runs and first long Linux pair use the first implementation commit `1b2a3b39cdba700ab561369931905cebc451c69f`. The final commit adds the bounded search when the first pool fails to fit. The later Linux and Windows controls use the final head. Linux ran in a four-CPU quota on a 16 GiB container. Windows ran on a two-core/four-logical-CPU hosted x64 machine. The experiment does not measure a physical 32 GB desktop.

## Complete airfoil results

| Host and sweep | Shipping | Desktop budget | Observed result |
|---|---:|---:|---|
| Linux, 1–10 GHz, one fresh pair | 4 workers, 331.91 s | 3 workers, 326.06 s | All 3,620 complex samples bit-identical, same ten certified meshes and backends, no retries |
| Linux, 1–4 GHz, final commit | 4 workers, 46.09 s | 3 workers, 49.27 s | All 1,448 complex samples bit-identical |
| Windows, 1–4 GHz, separate VM, final commit | 2 workers, 45.17 s | 3 workers, 39.06 s | All 1,448 complex samples bit-identical; 26 focused Windows tests passed |
| Windows, 1–4 GHz, A/B/B/A | 2 workers, 68.23 and 67.91 s | 3 workers, 58.11 and 57.34 s | 15.2% shorter mean time, 1,448 complex samples bit-identical on all runs |

On Linux, leaving one CPU slot available went from 3.14 to 2.95 measured mean CPU equivalents over the whole job. The first available plot arrived later, at 118.88 s versus 70.54 s, because the three available slots initially ran 10, 9, and 8 GHz; stock included 4 GHz as well. Peak summed RSS rose from 7.47 to 8.14 GiB although the peak concurrent RAM reservation fell from 13.75 to 12.29 GiB. A different overlap of the heavier frequencies changes the actual process-tree peak. One complete pair cannot establish a Linux speed improvement.

On Windows, all three candidate workers accumulated CPU time concurrently for about 48 s. Peak summed RSS rose from 1.72–1.73 GiB to 1.97–1.99 GiB. All measured Linux and Windows runs respected their recorded CPU and RAM grants.

On the shorter Linux sweep, a 50 ms offscreen Qt timer fired at p95 intervals of 52.6 ms on shipping and 53.2 ms on the candidate. The worst intervals were 789 and 543 ms, respectively. This single pair did not establish a responsiveness gain. On the exact final commit the full ten-frequency GUI planner accepted its first proposed width of three and reproduced all ten worker-grant and memory forecasts from the earlier completed numerical run. This last check replayed planning only. The final Linux field comparison used the four-frequency export.

The Linux archive contains the complete exports, process records, launch commands and scoring scripts. Its SHA-256 is `4ad6c229f60d9313dfcd12dc130cd38fbff744391b84cc09f82c98c70f515eed`. See `linux-summary.json` for the metrics and `local-batch.log` for the unattended test. Both Windows archive hashes and reproduction commands appear in `WINDOWS.md`.

On the final Windows revision, three workers overlapped for 31.4 s, and peak summed RSS went from 1.72 to 2.03 GiB. Each Windows comparison ran on its own hosted machine. Their absolute times are not interchangeable. Both macOS PR checks passed on the final commit, including the native builds and GUI launch on Apple Silicon and Intel.

[Production pull request](https://github.com/14cole/20261028_GRIM/pull/19) · [Windows findings, artifacts and commands](WINDOWS.md)
