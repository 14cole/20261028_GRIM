# Cloud dispositions · 22 December 2026

[Arithmetic](review.py) · [Recomputed results](review.log.txt) · [Dispatch tests](control.py). Run the scripts from a fresh checkout of main 9031e3af with the pinned G2D-0060 folder extracted at o and the pinned Windows tree at w. Use the existing GHOST environment and assertions enabled.

## G2D-0060 · Opus

[Reviewed revision](https://github.com/14cole/20261028_GRIM/blob/7720979d58ab02877e3f4588b9b04aeb45edafff/research/g2d-0060/REPORT.md). Accept the investigation as complete. Hold the replacement far operator.

- The ratios of per-arm median elapsed times, aggregated across seven cases, improved 15.66%. Taking the median of individual paired changes instead gives 19.19%. The slower strip case misses the 5% ceiling either way (+7.23%, individual pairs +6.30 to +10.69%). Its assembly median rose 7.92%. Separate polarization work and low rank are plausible explanations. Attribution requires the same operands and one isolated basis-sharing change. The one-thread 9,205-unknown strip test is a different size and workload.
- I recomputed far construction as assembly less exact and partial fetch time. Six of nine median paired ratios exceed 40%, with the foil at 69.22%. Keep that negative. Neither statistic justifies optimizing only the fastest case. The disc was held out independently of the seven and is distorted by calibration. Its 80% gain stays visible but outside the seven. Blades failed on both sides, all six attempts.
- Maximum reported full-row backward error over the six revised audit entries is 1.4e−13. The 12,800 circle recovers at a cost (356 vs 330 seconds). Seven isolated dispatch tests verified a single retry on numerical or allocation refusal inside list assembly, propagation of a second failure, and no swallowing of integrity failures or interrupts. The plan constructor only handles unsupported input at its own boundary. The probes do not establish recovery from arbitrary allocation failures or certify all shapes.
- Review uses recorded Linux outputs and local dispatch probes. No repeat of the full timing campaign.

## G2D-0065 · Persistent

[Reviewed revision](https://github.com/14cole/20261028_GRIM/blob/03ec972fed449ca8a085fff9fa2e827bd38574b3/README.md). Accept the Windows evidence. Hold unrestricted fallback and maintain forecasts.

- Verified the 121 listed file hashes, reconstructed the miss sets from all 114,076 angle records and matched 13,804 failing columns with no mask or criterion discrepancies. Each ordinary 14,440-column budget had 4,497 combined misses on main, 1,683 on 0061 and zero on 0063. For 0061 the operator term dominated 1,322 equilibration misses, the solve term 361. Data support treating both.
- At both budgets all 361 forced extreme VV misses on the bare path and on the solve-only variant had an operator term above 1e−12 and retained residual below it. The checked path cleared 5,776 columns, with near-dense storage. Norms alone cannot reconstruct a signed residual vector or prove exact cancellation.
- Recalculated from process sequence numbers, six-case median paired solver cost rose 3.07% at one thread and 2.06% at four. Working set rose 0.58% and 1.12%. This compares 0063 against 0061, not against main.
- The 13,120 system used 2,754,150,400 bytes per uncompressed matrix. The reported 6.02 GiB memory forecast exceeded the 6 GiB reservation. Both single-channel disk records retained that cap, matched the spool and matrix sizes and hashes, and restored offsets. No Windows process or original matrices were available in this cloud review. This verifies the published metadata only.
