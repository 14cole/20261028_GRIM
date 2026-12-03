# Independent rescore of Claude’s PR 29 and paired-spool review

Claude commit `f1c13cb82366241738301a40340deb734b11ae00`, report and raw files under `audits/claude-2026-12-03/pr29-and-reload/`. This is an archive rescore and source inspection. All field comparisons use complex amplitudes across all 180 angles for each polarization. The PR 29 score also normalizes each 180-sample frequency block to its own reference peak. Claude’s scripts store the arrays without coordinate labels. The submitted angle grid and frequency order come from the driver.

## Worker memory deferrals

Each sweep has 1,080 complex samples across three frequencies and two polarizations. In the single-failure case, 9 and 10 GHz published from workers, and only 9.5 GHz published from the parent. In the double-failure case, 9.5 GHz published from a worker, and 9 then 10 GHz published from the parent. Each frequency appeared once in the completion callback. Each expected error appeared exactly once in all four archived report texts, including the combined export’s report. The corresponding record in the driver JSON agrees. The original combined export and recovery folders are absent from the archive, so a second independent parse of the binary container or its manifest is unavailable.

| Injected frequencies | Worst TE deviation | Worst TM deviation | Reopened versus live |
|---|---:|---:|---|
| 9.5 GHz | 1.1885e−15 | 2.3102e−15 | byte-identical |
| 9 and 10 GHz | 1.1516e−15 | 3.3102e−15 | byte-identical |

Pooling the peak over all frequencies gives the report’s 1.11e−15 / 2.22e−15 and 1.15e−15 / 2.75e−15. The reopened fields from the folder produced by old main equal the saved old-main arrays byte for byte. The clean and old reports had zero deferral sections. The test uses a deliberate worker-only failure. Rendered report texts and execution data are present. The GUI and failed parent retries have separate coverage requirements.

## Spool reload

All 18 records on the one lossy dielectric pentagon were scored, consisting of 13 published jobs and five refusals. Each publication has two finite complex128 arrays of 180 samples and passed the discrete-system gate. Each size has both a funded 9 GiB Compressed reference and a 9 GiB Dense reference on the same fixed P1 mesh. All 13 comparisons against each reference appear in `scored.json`.

| Unknowns and budget | Stock | Patch | Patch process RSS peak | Worst patch difference vs funded / Dense |
|---|---|---|---:|---:|
| 5,998 at 1.0625 GiB | Reload refused, 72.5 s | Published, 91.3 s | 0.842 GiB | 1.402e−14 / 1.469e−14 |
| 5,998 at 1.125 GiB | Reload refused, 67.9 s | Published, 84.7 s | 0.879 GiB | bit-identical / 6.652e−15 |
| 12,000 at 4.0 GiB | Reload refused, 257.2 s | Published, 320.6 s | 2.748 GiB | bit-identical / 1.607e−13 |

At the three stock reload refusals, the only tile operator reported after collection was the unloaded spooled partner. The spool contained 557,537,968 bytes or 2,277,378,000 bytes, depending on mesh size. In the direct 1.125 GiB trim probe, collection alone left 756,117,504 resident bytes, then trimming took 32.1 ms and left 146,808,832. At 1.0 GiB both versions still refused the inverse storage cap before any reload. Successful small stock budgets began at 1.1875 GiB among the sampled points. Only one tight budget was tried at the larger size. Continuous boundaries, especially an estimated 4.5 GiB, remain unmeasured.

Dense took 16.10 and 69.70 s against funded Compressed at 83.94 and 309.16 s (5.21× and 4.44×). Dense sampled process RSS was 1.313 and 4.650 GiB, exceeding the budgets for the repaired runs. The paired runs show a reliability improvement. Every point has one timing. RSS sampling every 0.1 s measures this process and can miss a higher instantaneous peak. The diagnostic driver also invokes a garbage collection at reload in both variants. These fields verify same-mesh agreement only.

Above the 1,024-unknown hierarchical threshold, the archived Compressed cases explicitly use `verified_cur`. In the baseline source `ghost_backend/compressed/runtime.py`, `hierarchical` marks the source on numerical H-matrix rejection, and `pairable`, the native assembly and `_regional` can then reach a paired-tile reload even with the default `full` far method. A shared hierarchical pair's storage exception follows the separate-polarization H-matrix retry instead. Type-1 sheet inputs are excluded from partner setup in `ghost_backend/twod/solver.py`. The archived jobs establish neither the occurrence rate under defaults nor a natural default-case failure. No Windows/physical-desktop or new solver run is part of this rescore.

## Reproduction

From a Git clone containing Claude’s commit, with NumPy installed, run from the directory containing this file:

```sh
repo=/absolute/path/to/20261028_GRIM
raw=$(mktemp -d)
rev=f1c13cb82366241738301a40340deb734b11ae00
git -C "$repo" archive "$rev" audits/claude-2026-12-03/pr29-and-reload | tar -xf - --strip-components=3 -C "$raw"
python rescore.py "$raw/results" > "$raw/rescored.json"
cmp "$raw/rescored.json" scored.json
```
