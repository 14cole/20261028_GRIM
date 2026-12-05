# Closeout of the ordinary Dense allocation and reporting review

Claude reviewed product `56940a9` against `0d0ffcb` and recorded its decision at `9e2fd3b`. We rescored the 22 saved jobs using 119 pinned Git blobs and ran the complete GHOST test suite on the same product revision. The field metric is the maximum absolute difference over 180 monostatic angles divided by the reference peak, separately for each polarization.

## Reproduced findings

| Case | Previous behavior | Reviewed behavior |
|---|---|---|
| Strip, 4.95 GiB | Refused after 1,429 s. Peak RSS 5.344 GiB. | Both runs certified in 369 s. Peak RSS 4.136 and 4.186 GiB. Both complex fields were bit-identical to funded Dense. |
| Pentagon, 5.25 GiB | Certified in 537 s at 5.044 GiB on this host. Earlier runs sometimes failed. | Three certifications in 523–530 s at 4.426–4.910 GiB. Worst error against funded Dense was below 9.0e-17. |
| Pentagon, 5.5 GiB | Certified at 5.072 GiB. | Certified at 5.245 GiB. A single comparison cannot resolve an effect on peak RSS. |
| Strip, 4.00 GiB | Earlier cross-check refused. | Refused at 3.563 GiB and emitted no field. |

Both strip traces show about 1.5 GiB reclaimed before allocating the 3.157 GiB cubic matrix. Five of five targeted candidate runs certified under their grants. The strip baseline ran alongside other work, so these wall times should not be used as a general speed ratio. The hosted Windows pentagon in the previous round certified with 3.709 GiB working set and 4.096 GiB private commit. A physical 32 GB desktop remains untested.

The occupied 100/104 GHz chevron produced two Dense rejection records per frequency. Independently selecting the 180 samples for each frequency, the recovered solutions differed from the clean Dense runs by at most 1.50e-12 in either polarization. The failed 1.2 GiB run retained four attempted Dense rejections. Replaying those records through the Qt worker and save/reopen path retained the actual terminal error and all four records. We kept the final failure as the headline; expanding repeated attempt details is an optional presentation change. A zero-result run cannot be reopened as a completed solve. Its failed manifest retains the details.

The release suites passed on Linux (117 tests rerun here), Windows (117 tests on the reviewed product), macOS arm64 and macOS Intel. [Windows check](https://github.com/14cole/20261028_GRIM/actions/runs/47444587911) · [macOS checks](https://github.com/14cole/20261028_GRIM/actions/runs/47444561221)

## Replay

Run `python fetch.py sources` and `python rescore.py sources` from `claude-replay/` with an authenticated GitHub CLI and NumPy. `verified.json` contains the individual results. To exercise the real Qt message and recovery code against the archived error, run the following from `diagnostics/`, with TREE pointing to an export of `56940a9` and GHOST's Python dependencies installed.

```sh
QT_QPA_PLATFORM=offscreen PYTHONPATH="$TREE/tools/GHOST" python replay.py ../claude-replay/sources/audits/claude-2026-12-04/pr32-review/results/c_fail_p32.json
```

## Physical check on two simultaneous requests

We ran separate 48 GHz and 60 GHz requests in one Linux interpreter, each using certified Automatic, disk-backed Dense residuals and 180 monostatic angles for both polarizations. Each request had its own memory ledger. The two budgets were 1.25 and 1.625 GiB. Both ledgers were active for all four quadratic and cubic matrix checks. The two requests certified 470- and 586-panel cubic meshes, and **all 720 complex amplitudes were bit-identical to their serial controls**.

In a separate run, the 60 GHz request held an extra 1,232 MiB of touched memory. The 48 GHz request's cubic matrix passed the new allocation check when the whole process held about 1,400 MiB, above that request's 1,280 MiB allowance. The existing later check for disk residual workspace did count whole-process residency. It declined Dense on both degrees, and Automatic completed that request with Compressed. The other request completed with Dense. Both certified, and the worst complex field difference from serial Dense was 1.81e-13 of peak. The pre-PR base reproduced both choices and the same fields. This limitation concerns simultaneous requests sharing an interpreter; desktop frequency workers run in separate processes. The shared-interpreter physical run covered Linux. Its scripts, literal geometry, per-request ledger events and raw arrays are in `shared-requests/`.

## Integration decision

Merged [PR #32](https://github.com/14cole/20261028_GRIM/pull/32) at `414bb11`. We verified the entire merged tree matches reviewed commit `56940a9`. Automatic now has the earlier ordinary disk-backed Dense allocation check, and the saved Solve report carries original Dense rejection reasons. No settings changes are required to use the fix.

This closes the PR #32 investigation. The one separate follow-up justified by the pressure run is ownership accounting at the final disk residual check if an application needs several solve requests in one interpreter. It is not necessary to reopen the matrix-allocation change or change the terminal error headline.
