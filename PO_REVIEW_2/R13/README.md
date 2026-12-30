# R13 · Six real jobs through the window

**The queue preserved all six inputs and all 1,296,000 complex samples, but a single trip through Show in Plotting left one of the six files behind.**

At `c7edff98`, Codex drove GRIM's Linux Qt window offscreen using a fresh settings file. This was a scripted interaction through widgets with a substituted file chooser, real worker threads, real solves and saved responses. It does not measure how long a person takes or establish Windows behavior.

Run `python PO_REVIEW_2/R13/window.py` with GRIM's dependencies. See [the observations and six array hashes](observations.json) and [the study inputs](../R12/study.py). The optional directory argument keeps the files. Use an empty directory. The script sets the one-worker CPU budget, without changing calculation code.

Run `python PO_REVIEW_2/R13/verify.py` to repeat the headless calculation and compare every filename, array shape and SHA-256 digest against the window results. [Headless results](headless.json) come from a separate stock rerun. The comparison uses the bytes of each complex array in C order. For a comparison on another machine run both scripts on that machine. The `accepted` times in the original observations were transcribed from the six queue log entries. The script now saves those timestamps directly.

## Steps and observations

1. **PO Solver.** Set meters and enter 50 frequencies from 1 to 10 GHz, 360 azimuths from 0° to 359°, and four elevations at 0°, 10°, 20° and 30°. Load each isolated 12-triangle fin in turn. For each choose the magnetic and dielectric example files, pressing Solve after each choice. These are full-size result arrays on a small geometry workload. The proposed output names kept the mesh and material distinct.
2. **Queue.** All six entries were accepted by 5.93 seconds. The first ran while five waited. The window reused the angle and frequency entries. All files had the expected axes and VV, HH, VH shape. All six result hashes matched an independent invocation of the unchanged headless PO path in R12. This checks file and job identity only.
3. **Selection.** When the queue finished, the only checked result was the last one. Checking all six in order displaced the first, rectangular with the magnetic coating. The saved response remained intact. The [five-run limit](../../GRIM_Backend/po/runs.py#L391) is intentional. The comparison can silently become unbalanced if a user assumes the checked set still contains both coatings of every shape. Another selection and transfer is required to include the first result.
4. **Plotting.** Select the tenth frequency and 20° elevation and show VV and HH. Plotting received five datasets and ten curves. All ten matched the PO view at every abscissa and within 10⁻⁸ dB. No archive was overwritten.
5. **Assembly.** Return to PO Solver, select the sixth row and send it to Assembly. It received the swept dielectric result and the swept mesh and proposed a distinct vehicle filename. Only the marked row went across. There was no Assembly build in this test.

The six solves finished by 72.12 s. File checks, plotting and the handoff finished by 75.24 s. Peak RSS was 330.6 MiB. This includes startup after imports, the queue, CPU contention and automated input. It excludes generating the fixtures. It does not include initial package loading. The application issued no modal warning in this sequence.

The earlier [file identity tests](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8203301943) cover stale metadata and loss of Assembly edits with synthetic files. The fresh run here did not simulate those adverse events. No physical error, reference uncertainty or 3 dB gain can be inferred from successful transfers.
