PLOTTING INVESTIGATION (Codex): T10, Whole-window timing and memory

Investigated `86a884201a89e25cbbef3b55376a9099884b41f6`. [Scripts, timing logs and figure](https://github.com/14cole/20261028_GRIM/tree/0596f9dcc329765876fa770aa5f4231ee5aec660/review/plotting_codex_2/t10) on `review/plotting-codex-2`, folder `review/plotting_codex_2/t10`, commit `0596f9dcc329765876fa770aa5f4231ee5aec660`. Linux x86-64, 4 CPU quota, 16 GiB memory limit, Python 3.12.14, pinned requirements, Qt offscreen, 1200 × 850, single BLAS thread. From repository root after setup run this command for T10.1–3.

```sh
D=review/plotting_codex_2/t10 && bash "$D/run.sh" && bash "$D/paint.sh" && QT_QPA_PLATFORM=offscreen .venv/bin/python "$D/figure.py"
```

**Answer**

Check the fit size before waiting for Mask Cut to open. Cropping the displayed scene makes the large coherent image feasible here but leaves the fit at 33.4 GiB estimated. Keep all acquired samples when comparing levels and avoid inferring a speedup from a different field of view. A refusal time below is time until the message, with no cut result.

**T10.1 · limit · GRIM_Backend/ui/dataset_actions.py:1303–1332, plotting/requests.py:168–202, plotting/actions.py:2460–2488, isar/backprojection.py:22–72, ui/mask_cut.py:396–421.** Warm uncompressed .grim, HH, ±15°, 8–12 GHz, unit point at center with gain alternating 0/+1 dB. Expect Hann peak +0.51438 dB and slider step to +1 dB. Got image peaks within 0.001 dB and slider within 0.0001 dB. The 721 × 401 full result used 2849 × 1711 coherent pixels and 2103 × 1913 Composite pixels. Finish Cut includes replot of the ±0.4 m square Include. Drawing time excluded. Both ±1 m cases used 333 × 231 coherent pixels and 1025 × 1025 Composite pixels, still using all measurements.

**Elapsed seconds / longest GUI heartbeat gap in seconds / peak process RSS in MiB.** Each column is one fresh process. See `paint_*.csv`. Load is file drop to table, slider is one Next frequency on Azimuth Rect, Waterfall is azimuth × frequency. Plot timings include computation, publication and event processing with observed Qt paint events, no forced redraw.

| Action | 721 × 401 full | 721 × 401 ±1 m | 7200 × 2000 ±1 m |
|---|---:|---:|---:|
| Load | 0.096 / 0.036 / 238 | 0.062 / 0.045 / 240 | 0.904 / 0.039 / 672 |
| Waterfall | 0.413 / 0.381 / 273 | 0.374 / 0.276 / 275 | 1.880 / 0.719 / 728 |
| Slider | 0.116 / 0.067 / 273 | 0.128 / 0.072 / 275 | 0.157 / 0.102 / 619 |
| Composite | 3.612 / 0.439 / 385 | 2.471 / 0.383 / 288 | 91.359 / 0.237 / 684* |
| Coherent ISAR | 1.295 / 0.336 / 588 | 1.077 / 0.236 / 297 | 28.109 / 0.355 / 684 |
| Open Mask Cut | 1.168 / 0.239 / 633 | 0.859 / 0.231 / 298 | 27.860 / 0.237 / 905 |
| Finish Cut | 6.149 / 0.352 / 999 | 5.210 / 0.276 / 788 | **refused** 0.485 / 0.224 / 1346 |

*Large Composite required the T10.2 prototype. With a 6 GiB GUI setting, the full 7200 × 2000 coherent image stopped in 0.118 s at planning. Its 28471 × 8543 pixels call for an estimated 14.52 GiB. Full Composite also stopped in planning (0.094 s), and I did not force a full field of view through the memory checks. See `paint_preflight.txt`.*

**T10.2 · fault · plotting/modes/isar_render.py:345–365 and isar_mode.py:495–497,562–570,1898–1909.** Composite consults a 2 GiB fallback in geometry planning before applying the 6 GiB selected policy. Both full and cropped large jobs stopped on a 4.62 GiB sublook estimate. Expected the estimate to fit. The cropped control is in `cropped_check.txt`. Only the output and actual sublooks are cropped later.

**Prototype** — Wrap the original click in the existing compute_memory_policy using the same 6144 MiB selected in the window. No allowance above budget. The cropped large Composite now completes. Its entire native display array matched byte for byte with a separate process using the legacy environment variable alone, and the small Composite and ISAR matched unwrapped runs. See `verify.py` and digests in the text logs. Small Composite took 4.33 s unwrapped and 4.15 s wrapped in the extra-draw controls. This single pair cannot establish a speed difference. The gain is a usable result, with more memory potentially committed than under a 2 GiB fallback. Only use the selected policy if it fits available resources.

**T10.3 · limit · isar/masking.py:251–269 and isar/mask_operator.py:55–75.** Opening Mask Cut rebuilds the image. On the large case the subsequent fit refused a 16675 × 5947 grid. Even the sample-only lower bound for 14.4 million finite cells was 9.40 GiB under this cost model. `capacity.py` tests that bound without allocating the fit. It correctly anticipates refusal at 6 GiB here and makes no decision for the smaller selection, whose estimated fit size is 0.60 GiB. This bound cannot accept a fit, cannot assume every cell is finite for incomplete data and does not apply to a full-fit identity mask. No measured large successful cut time or peak memory is claimed.

**Limits** — A 10 ms precise Qt timer measures event-loop gaps, not physical keyboard latency. RSS includes retained data and mapped pages, polled every 5 ms with endpoint samples. Short peaks can escape it. Times depend on scene, caching, host load and display. The parallel session tests were running. Other CSVs include a forced final draw for repeat checks, sometimes under heavier CPU load. No cold disk, network, Windows or physical display tests. Repeat on the target workstation with adequate memory and real sample support before setting performance expectations.
