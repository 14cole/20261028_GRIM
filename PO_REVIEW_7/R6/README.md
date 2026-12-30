# R6 · Run the three proposed changes together

**The trial passed 11 of 15 review tests, up from nine, and reproduced all 4,080 selected complex results from the separate trials, while a 33° turn and two diagonal changes still moved levels by more than 3 dB.**

[Readable changes](candidate.py) · [Exact patch, gzip](candidate.patch.gz) · [Submitted results](base/observations.json) · [Trial results](trial/observations.json) · [Interaction data](interaction.csv) · [Interaction depth](interaction_depth.csv)

## What was tested

The [41aabfea submission](https://github.com/14cole/20261028_GRIM/tree/41aabfea436872bfef0e7a5c8cd0489cd7363c6a) already contains the new slotted-wall, joint, step and octave changes. I used two separate Git archives of that revision. [candidate.py](candidate.py) writes to a new directory only. The resulting diff retains the line endings of each source file. The runner regenerates the diff, compares the bytes and checks it applies to the untouched archive. No application file in the checkout is edited.

1. [R1](../R1) groups frequencies by which edge faces have zero impedance before constructing the grazing table.
2. [R2](../R2) checks the geometric normal in the contact search, admits starts near the rim, retries a failed confirmation closer to the lip, and guards a discarded out-of-range multiplication.
3. [R3](../R3) includes the third side when estimating bend and fan. It expands both joint proximity comparisons by 64 machine epsilons times the body extent. The larger diagnostic with quartered subdivisions, an all-pairs diameter and uncapped ray groups is excluded.

Codex built the comparisons outside GRIM. Symmetry and independence of unrelated frequencies give an exact expected **change** of 0 dB. Absolute electromagnetic uncertainty is unknown. Azimuth increases from +x toward +y, elevation up from the waterline. Depth measures the distance below the reference peak on each sampled azimuth cut, separately by polarization and frequency. Every difference is test minus its own control. The threshold uses unrounded magnitudes greater than 3 dB.

## Independent regression suite

[Original test definitions and meshes](../../PO_REVIEW_3/R2) · [Submitted levels](base/levels.csv) · [Trial levels](trial/levels.csv) · [Submitted depth](base/depth.csv) · [Trial depth](trial/depth.csv)

| 238 comparisons per method | Submitted | Trial |
|---|---:|---:|
| Passes out of 15 tests | 9 | 11 |
| Shifts over 3 dB | 6 | 3 |
| 20 to <30 dB below peak | 2 | 0 |
| 40 to <50 dB below peak | 2 | 1 |
| 50 to <60 dB below peak | 2 | 2 |
| CPU seconds / elapsed seconds | 23.16 / 64.99 | 22.47 / 75.66 |
| Peak MiB | 335.7 | 328.1 |

All other depth bands had zero misses. Three gains, zero losses. The absolute discrepancy grew by more than 0.000001 dB on 19 comparisons. The two newly passing tests are the mirror and mixed-metal checks. The latter uses a stricter tolerance of 0.000001 dB. On a 12-triangle box at 1.018 GHz, 20°/0° VV, changing the separate 1 GHz row to metal moved −26.596688 to −26.606279 dBsm (−0.009591 dB, 4.164 down). Both trial calls gave −26.596688 dBsm.

| 10 GHz · mesh · operation · az / el / pol | Submitted pair, dBsm | Δ / depth, dB | Trial pair, dBsm | Δ / depth, dB |
|---|---:|---:|---:|---:|
| 840 · mirror · 79.5° / 13° VV | −49.166 → −55.991 | −6.825 / 44.529 | −50.247 → −52.154 | −1.906 / 45.624 |
| 840 · mirror · 213° / 13° VV | −32.830 → −29.677 | +3.153 / 28.193 | −31.082 → −31.827 | −0.745 / 26.458 |
| 840 · turn · 79.5° / 13° VV | −49.166 → −39.551 | +9.615 / 44.529 | −50.247 → −41.262 | +8.985 / 45.624 |
| 840 · turn · 213° / 13° VV | −32.830 → −28.597 | +4.233 / 28.193 | −31.082 → −28.831 | +2.251 / 26.458 |
| 3,664 · flip · 89° / 60° HH | −37.911 → −33.041 | +4.870 / 50.984 | −37.911 → −32.855 | +5.056 / 50.985 |
| 3,664 · flip · 222° / 60° HH | −40.457 → −33.802 | +6.655 / 53.530 | −38.990 → −33.878 | +5.112 / 52.064 |

[Submitted transformations](base/motion.png) · [Trial transformations](trial/motion.png) · [Submitted lists](base/frequency.png) · [Trial lists](trial/frequency.png)

The turn rotates both the look and mesh 39 by 33° around +z. The mirror negates x and uses 180° minus azimuth. On the example rocket, 1,082 coplanar diagonals were flipped. Two further failures concern geometry and selection. Cases 39, 787 and 851 each still omit one of the tested right-angle tip segments. This observation alone gives no dB error. Asking for six distinct result files leaves files 2–6 selected and plotted without a modal prompt. The five-slot limit is intentional. The review test detects displacement of the first comparison. All six files survive.

## Interactions between changes

[File and coating checks](interaction1.png) · [Thin joints](interaction2.png) · [Mirrors](interaction3.png) · [Driver](combined.py)

I ran the patched archive directly, with no in-memory trial overrides. At each point the reference was the corresponding separate trial on the same input and mesh. All complex differences were exactly zero in these runs. Lines and open circles coincide in the level plots. The comparison includes repeated inputs and both polarizations.

| Source | Selected checks | Complex values |
|---|---|---:|
| [R1 saved output](../R1/saved.npz) | Picked and F alone and grouped, uniform and partitioned slot | 1,728 |
| [R2 geometry](../R2/extra_raw.npz) | J, foil and L, one and automatic bounces, alone and grouped | 1,728 |
| [R3 local](../R3/sweep_local.npz) | 1057 and 1043, original and mirrored, 78 azimuths each | 624 |

The first two sets have 72 azimuths by 5°. The last adds six directions near 161° and 213°. This checks compatibility on selected inputs. It gives no new validation of physical accuracy. The local changes alone introduced ten symmetry misses in the wider R3 trial. The R2 geometry change lost 75 looks against one-solid controls. I would test each part separately before adopting this patch as a unit.

## Application tests and process ownership

[Submitted](base/submission.csv) · [Trial](trial/submission.csv) · [Submitted in isolation](base/isolated.csv) · [Trial in isolation](trial/isolated.csv) · [Small reproduction](pool.py) · [Observed process IDs](pool.json)

The selected unmodified modules were test_assembly_mesh, test_assembly_round_body and test_po_solver, including Qt offscreen tests. Both runs had the same 168 passes and five failures out of 173, with no errors or skips. All five SharedLooks tests then passed in fresh interpreters on both exports. The [submitted run](base/submission_cost.json) used 551.23 CPU seconds, 1,001.79 elapsed seconds and 2,205 MiB peak. The [trial](trial/submission_cost.json) used 554.46 CPU seconds, 961.57 elapsed seconds and 2,090 MiB peak. These single runs under varying load cannot establish a speed advantage.

The separate control starts a fresh Python interpreter, runs Joints.test_nearer_to_the_exact_solution, and records every live child and the private GHOST near-interaction executor's worker IDs. That test passed. The same five workers were present before and after all five SharedLooks tests. Every failing assertion expected the entire interpreter to have no children, and each listed all five GHOST workers. After calling close_near_process_pool(), all five passed in the same interpreter, leaving zero children. The [GHOST pool](https://github.com/14cole/20261028_GRIM/blob/41aabfea436872bfef0e7a5c8cd0489cd7363c6a/tools/GHOST/ghost_backend/bor/near_parallel.py#L235-L287) deliberately stays available for reuse. Child counts can vary on other machines.

These five failures reflect test isolation. Check for additional children relative to the initial set, or close the GHOST pool at the fixture boundary. The strict-suite timings above are single runs on a shared Linux host with one BLAS thread. CPU and peak memory in the application test logs cover the parent process only.

## Repeat

Run `bash PO_REVIEW_7/R6/run.sh` from this review checkout on Linux with Git, gzip, NumPy, SciPy, pandas, Matplotlib and the GRIM and GHOST dependencies including PySide6. The driver uses temporary exports and replaces only review evidence. A completed run can contain the expected failures. Use `python -B PO_REVIEW_7/R6/check.py` for offline verification.
