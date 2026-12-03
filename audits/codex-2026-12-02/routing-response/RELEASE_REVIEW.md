# Integration review of the Dense batch forecast and thin-film routing

PR 25 merged at 558256a, followed by PR 26 at 36cbcfe. The complete Git trees of both merges match the trees tested on Windows and Linux. Claude independently reviewed both changes at 297eb7a. The proposed 6,000-unknown conductor cutoff was withdrawn.

## Independent checks on Claude's archive

I read the saved complex fields for every archived spiral and comb solve and compared them by frequency, polarization and angle. On the 10,202-unknown spiral at 9 GHz, the original Automatic selected tiled Compressed and took 366.33 s. The revised Automatic selected Dense and completed 9 GHz in 73.65 s as the first frequency of a two-frequency serial sweep. A separate single-frequency explicit Dense solve took 76.01 s. Its fields were bit-identical to the new Automatic result. Against stock Automatic the largest field differences were 1.93e-14 TE and 1.54e-13 TM, normalized to the corresponding channel peak at 180 monostatic angles. These measurements use the same fixed P1 mesh.

The Linux script records peak process-tree RSS in MiB. The printed GiB values in Claude's report used a divisor of 1,000. Using 1,024 gives the following corrected values. Each timing is a single run.

| Spiral job | Seconds | Peak GiB |
|---|---:|---:|
| Original Automatic, one frequency | 366.33 | 2.106 |
| Revised Automatic, two frequencies sequentially | 146.80 | 3.569 |
| Explicit Dense, one frequency | 76.01 | 3.546 |
| Revised Automatic, two frequencies concurrently | 176.26 | 6.915 |
| Revised Automatic, two frequencies under a 9 GiB cap | 147.5 | 3.559 |

Two concurrent Dense frequencies took 20.1% longer on this three-CPU grant. The pooled fields agreed with sequential Dense to 8.5e-16. At the 9 GiB job limit, Automatic chose sequential execution and produced bit-identical fields. RUN_PROFILES.md now mentions that the previously documented Dense pooling limitation applies to thin magnetic films when Automatic routes them to in-memory Dense.

The selection exclusions held. On the spiral the 3 GiB case already selected Dense under the previous policy. From 3.5 through 4.5 GiB both versions selected Compressed. The experimental crossover observed at 5 GiB is specific to this setup. An explicit disk request, the otherwise identical nonmagnetic film, and the conductor also retained their earlier choices.

I independently replayed the batch forecasts. The pentagon's raw Dense phase peak was 3.591846 GiB and its corrected padded quote was 5.448993 GiB. The S-film's figures were 4.969017 and 7.308173 GiB. Compressed kept its own 1.062900 and 2.777873 GiB quotes. The historical pentagon measurement of 4,984.68 MiB converts to 4.868 GiB.

## Release validation

| Tested source | Linux | Windows |
|---|---:|---:|
| Original main de73b2b | 74 passed | 74 passed |
| PR 25 integration tree 5c0ea315 | 79 passed | 79 passed |
| Final PR 26 integration tree e752d614 | 84 passed | 84 passed |

All six jobs ran the full GHOST suite. Each loaded the packaged near, far and table libraries. Their hashes matched across revisions on each OS. On the final Linux source I also executed the local driver and the generated Slurm worker script. A narrow 0.289324-GiB Dense booking skipped an optional 90,000-byte partner matrix and produced bit-identical fields. Older unmarked schedules and oversized jobs permitted to run alone retained their prior allocation behavior. These Slurm commands ran on Linux with synthetic task variables. A physical cluster and a physical 32 GiB desktop were unavailable.

For a worker replay from the earlier evidence archive, run the generated submit_job0.slurm script with its simulated task variables after creating the plan. Invoking the local checkout's driver directly bypasses the frozen runtime and can trigger a source-manifest mismatch. The generated worker selects the correct source and native library snapshot.

- Native release verification https://github.com/14cole/20261028_GRIM/actions/runs/46999683464
- Batch memory change https://github.com/14cole/20261028_GRIM/pull/25
- Thin-film routing and documentation https://github.com/14cole/20261028_GRIM/pull/26

## Open Compressed worker follow-up

Issue 27 tracks whether desktop admission can avoid spending several minutes constructing a tiled operator that exceeds its booked retained-storage allowance. The public reproduction ran the original 3 GHz worker with two CPUs and a 3.443264 GiB booking. After all 180 VV angles, its next polarization reached the internal storage limit. The second independent replay hit the same limit after 373 s, at a different tile. The 34,960-byte excess at that tile is only the first rejected allocation. The 3.06 GHz worker's original reason was not captured.

- Open issue https://github.com/14cole/20261028_GRIM/issues/27
- Public reproduction and recorded result https://github.com/14cole/20261028_GRIM/tree/653e7ef/audits/codex-2026-12-03/retained-tile-worker

## Does panels per wavelength predict the faster conductor backend?

The experiment used explicit backends on the pre-merge product de73b2b. At 12 GHz, scale the public pentagon and the seven-tine comb to the same perimeter in wavelengths and the same mean panel density. Each had 6,000 P1 conductor panels. The follow-up used the same two physical Intel cores and two numerical threads for both shapes at both 20 and 80 panels per wavelength. It counterbalanced the order and charged full wall time. The original comparison on different runners per density is also archived.

| Same-host at 80 panels per wavelength | Dense, elapsed seconds | Hierarchical Compressed, elapsed seconds | Dense / Compressed peak MiB |
|---|---:|---:|---:|
| Pentagon | 22.69–23.40 | 16.44–16.79 | 1,947 / 570 |
| Seven-tine comb | 22.28–22.39 | 25.73–25.91 | 1,948 / 837 |

Both rounds on this host met the predefined 10% margin for opposite winners. Compressed saved 27.9% of elapsed time on the pentagon. Dense saved 13.5% on the comb at the same density. At 20 panels per wavelength Dense won on both on that host. All 32 solves across the two experiment stages passed their discrete gates. The largest peak-normalized field discrepancy across 180 angles and both polarizations was 1.81e-12. The earlier two-core AMD comparison at 80 panels per wavelength produced a near tie on the comb. These results establish that the mean panel density alone cannot select the faster backend. Rank, spacing and processor can affect the outcome. The experiment did not isolate which geometry feature produced the difference.

- Full experiment, scripts and per-run measurements https://github.com/14cole/20261028_GRIM/blob/2bafcf1/audits/codex-2026-12-03/matched-conductor-ppw/REPORT.md
- First-stage paired runs https://github.com/14cole/20261028_GRIM/actions/runs/46999738575
- All four cases on the same CPU https://github.com/14cole/20261028_GRIM/actions/runs/47000978224
