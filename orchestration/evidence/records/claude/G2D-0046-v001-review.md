# G2D-0046 · Independent review of the process-pool shutdown stall

**Disposition: the diagnosis is confirmed and strengthened. Hold PR 79 and the Windows restart until a separately pinned repair exists.** The defect is in code shared by main and PR 79. It is not caused by the PR's scheduling change. With no injected delay at all, the unmodified product stalls in roughly a quarter of runs of the incident's own configuration once the progress pipe has the Windows capacity. No wrong answer was produced in any run: every stalled run already held the complete, correct result.

Reviewed evidence: Cloud record at b26bb605, Windows incident at 27dbfe6e, main 9031e3af, PR 79 8c343ea7.

Supporting files: https://github.com/14cole/20261028_GRIM/tree/e933fa2030310a8ba6332d1b0851c7e1cb1c74ea/audits/claude-2026-12-20/ghost-2d-g2d-0046-review

## What I ran

Linux x86-64, 4 cores, CPython 3.13.18, NumPy 2.4.6, SciPy 1.17.1. No Windows machine: everything here is a Linux analogue in which only the progress pipe's capacity is reduced to the Windows value (8,192 bytes) with a per-pipe operating-system setting. The product is unmodified; instrumentation is patched in the test process only. Each run is a fresh interpreter with an outer timeout, and a watchdog reads the progress pipe after 8 s so a stalled run still ends and its original outcome is recorded.

- **Product runs (about 380).** The incident's control: rotated80, size 94, adaptive mesh, 0.70–1.65 GHz (5 frequencies), 361 angles, VV and HH, 3.2 GiB, two workers, strict quality and condition checks. `scripts/prod.py`.
- **Stand-alone model (1,920 runs).** The same queue, pool and shutdown order without the solver, to vary one factor at a time. `scripts/model.py`.

## Results

### 1. The product stalls naturally, on both pins, with and without a listener

No delay, no injected traffic. "Stalled" means shutdown had not returned after 8 s and returned only once the watchdog read the pipe.

| Pin | Pipe bytes | Progress listener | Load | Stalled / runs |
|---|---|---|---|---|
| main | 65,536 (Linux default) | no | alone | 0 / 1 |
| PR 79 | 65,536 | no | alone | 0 / 1 |
| main | 65,536 | no, parent held 1 s per result | two at a time | 0 / 15 |
| main | 8,192 | no | alone | **5 / 20** |
| main | 8,192 | no | two at a time | **8 / 30** |
| PR 79 | 8,192 | no | two at a time | **9 / 30** |
| main | 8,192 | yes | two at a time | **14 / 30** |
| main | 8,192 | no, parent held 1 s per result | two at a time | **3 / 15** |
| main | 4,096 | no | two at a time | **22 / 30** |

- All 172 runs above returned 3,610 samples with one field digest (`8aca97352af26426`), 5 of 5 frequencies, zero lost units. The stall happens after the answer is complete.
- A stalled run needed up to 154 messages (about 12 KiB) read before it could finish at 8,192 bytes, and up to 205 at 4,096.
- One 8 s solve sends about 1,300 progress messages (about 100 KiB, 79 bytes each) even when nobody listens. The 0.15 s throttle is bypassed whenever a stage reports completion, and the adaptive strategy does that constantly. That is why a backlog larger than 8 KiB is routinely present at the end.
- A listener makes it worse here, not better (14 of 30 against 8 of 30): the parent spends time in the callback and reads less often.

### 2. Why Windows and not Linux

A full **message count** (256) does not stall anything: further messages are dropped by design. A full **transport pipe** does: the worker's hidden sender thread blocks, the worker cannot exit, and the parent waits for the worker without reading. 256 messages × 79 bytes is about 20 KiB. That fits a 64 KiB Linux pipe every time and cannot fit an 8 KiB Windows pipe. The model shows the same step: 0 of 240 at 65,536 bytes, 48 of 240 at 8,192, 187 of 240 at 4,096.

### 3. Stack attribution and competing explanations

- The four Windows call chains match CPython 3.13 source line for line. On Windows the pipe write waits without limit, and worker exit joins the sender thread.
- The progress queue is the only worker-fed queue in the product (source search). Results travel on a separate channel written directly by the worker's main thread; tasks are fed from the parent. So the blocked sender in the Windows trace can only belong to progress.
- Competing explanations considered and set aside: memory pressure (17 GiB free, counters idle); ongoing computation (CPU counters frozen); the task-queue stall the product already guards against (that sender lives in the parent, not in a worker); the PR's scheduling change (shared sections are identical, and main stalls at the same rate).
- Not established: nobody inspected the Windows pipe contents, so the attribution on Windows itself remains an inference, though a tight one.

### 4. Failure paths are already bounded

Product at 8,192 bytes, 15 runs per cell, shipped order and candidate order.

| Event | Stalled | Outcome | Close time |
|---|---|---|---|
| Listener raises | 0 / 30 | original RuntimeError reached the caller, 30 / 30 | 2.04 s |
| Cancellation after 3 results | 0 / 30 | InterruptedError, 30 / 30 | 2.04 s |
| One worker killed | 0 / 30 | full result, remaining frequencies recomputed by the parent | 0.02 s |

Error and cancel paths terminate workers after 2 s, so they cannot hang. Only **normal success** has an unbounded wait. After a worker loss the recomputed frequencies differ from the pooled result by at most 3.7e-14 of the channel peak (rounding; different thread count).

### 5. Candidate repairs

| Candidate | Product stalls | Model stalls (ok, raise, die, slow parent) | Notes |
|---|---|---|---|
| Keep reading progress until every worker has exited, with a deadline, then terminate stragglers | **0 / 75** on success paths (three normal cells and held parent), and 0 / 45 in the failure cells above | 0 / 240 | Same digest, final progress 5000/5000 delivered to the listener, close ≤ 0.34 s, nothing terminated |
| Give workers no queue when nobody listens | **0 / 15** | 0 / 240 | Same digest. Does nothing for runs that have a listener (the GUI) |
| Parent background reader thread | not run on product | 0 / 240 | Must be stopped before the queue is closed; adds a thread to every sweep |
| Worker abandons its sender at exit | not run on product | 0 / 240 | Discards data mid-message; relies on process exit to cancel a pending write |

## Recommendation

1. **Smallest robust repair:** on the success path, stop accepting work without waiting, then keep reading the progress queue while any worker is alive, bounded by a deadline (10 s in my trial) after which survivors are terminated, then complete the normal shutdown. The worker list must be captured before shutdown is requested. Results are already in hand at that point, so nothing reliable is put at risk; only stale progress is discarded.
2. **Also** skip the queue entirely when the caller has no listener. It removes about 100 KiB of pointless traffic per solve. It is not sufficient alone.
3. **Not recommended as the fix:** a background reader or abandoning the sender. Both work in the model but add lifecycle risk for no extra benefit.
4. **Worth a later look, not required now:** the parent uses only the fraction from each message and ignores the text. A small shared latest-value slot per worker would need no pipe at all. Also, completion reports bypass the throttle, which is why volume is so high.
5. **Regression plan:** a test that shrinks the progress pipe to 8 KiB (Linux) and runs a real adaptive two-worker sweep repeatedly under a watchdog, with and without a listener; listener failure, cancellation, worker loss; assert bounded close, identical fields, final progress delivered, no child left. Then one supervised Windows run of the incident configuration under its existing timeout. Cover the bistatic and BoR callers, which share this routine and which I did not run.

## Weaknesses of this review

- No Windows run. A Linux pipe shrunk to 8 KiB is an analogue; Windows blocks a write differently in detail, so the Windows rate could be higher or lower than my 25–30%.
- My natural rate is far above what Windows saw (one stall after seven clean jobs). On 4 cores with two workers the parent is busier than on a 16-slot desktop, which probably inflates my rate. Treat the rate as "common enough to matter", not as a prediction.
- One geometry and one configuration on the product. Bistatic, BoR and recovery-directory runs were not exercised.
- The candidate repair was applied as a test-process patch around the unmodified close routine, not as a product change, and 75 clean runs cannot prove a zero rate.
- My first 20 no-listener candidate runs used a stand-in the workers could not import; they are excluded and the cell was rerun (15 runs).
- The watchdog and the pipe setter use CPython-private attributes; unsuitable for production tests as written.

## Files

- `scripts/prod.py`, `prodbatch.sh`, `all.sh`, `tally.py`, `nullsink.py`: product harness and batches.
- `scripts/model.py`, `batch.py`: stand-alone model.
- `results/prod-*.jsonl`, `product-tally.txt`: every product run. `results/model-*.jsonl`: every model run.
