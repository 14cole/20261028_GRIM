# G2D-0027 · Replay, streaming and recovery

Cloud Linux investigation · 21 December 2026 · [42 checked traces](G2D-0027-v001-integrity.csv) · [Earlier research kit](https://github.com/14cole/20261028_GRIM/tree/28d992dca921b9c410da1d1e752b0ca97413f6f5) · [Starting review](https://github.com/14cole/20261028_GRIM/blob/fbfd0a4db4f5076480a56da6475dd81a0974c545/orchestration/evidence/records/claude/G2D-0023-v001-review.md)

**Keep the change isolated for review.** The earlier research patch safely replayed buffered angles in real solves and recovered the tested interruptions. Two targeted problems warranted a small research amendment. A change in the first batch left the version guard able to accept another change. Two streaming error paths stopped without explicitly invalidating already delivered cuts. No invalid result from either path was observed on a natural production solve.

## Revisions and method

Kit means main 9031e3af37857db4cd78c330b57722d0f03885a4 plus the pinned correction.patch and consistency.patch. Bounded means that same isolated export with guard.patch, SHA-256 90c8e1c6c8fde84cf87deb3cac601844736ca70c6e0aeab0d1d6688efe62a360. Only fields.py differs. Count the first observed generation change even if there are no old angles to replay. Reject a second change or skipped generation. For a streamed change, hierarchical rejection or operator integrity failure, signal that the consumer must discard the cut. Preserve the numerical exception class for outer recovery. Delivered callback effects cannot be undone.

Linux x86-64, Xeon Platinum 8573C, four CPU quota, 16 GiB cgroup, Python 3.13.5, NumPy 2.4.6, SciPy 1.17.1. Each small solve used one thread, weighted hierarchical compression, automatic RHS, P1, the kit's 260-panel-per-interface asymmetric grain with relative core permittivity 12, 1,040 unknowns and a fixed validation seed of 777. Incidences 0–39 degrees, bistatic observations 79, 0 and 265 degrees. Batch widths were 13, 13, 13 and 1. The principal trigger was in HH at 1 GHz. Strict quality gating remained enabled.

Real sampled-row rejection was exercised by returning 2e−12 from the sampled check once, forcing the normal tighter rebuild. The double-change and skip tests also injected a version counter transition after a real solve to exercise branches otherwise protected by the factor's single-rebuild rule. They do not demonstrate a second natural rebuild. For restart, an InterruptedError was injected before solving the first replacement batch. Tests ran in disposable directories. No user checkpoint was modified.

## Findings

* Changing HH in batch 1, 2 or 4 returned the same 80 complex fields byte for byte in all three cases. The latter two discarded 26 and 40 prior and current columns. The clean solve and real replay cases matched their counterparts before the additional guard.
* Both trees rejected a skipped version, a second change during replay and a second sampled refusal. In the first-then-second challenge the prior patch instead published one frequency after accepting a second, synthetic transition. Its fields matched the single-change control. The amendment rejected the sequence and published nothing.
* Clean bistatic output completed all 80 polarization cuts. A first-batch change was safe. Late changes stopped after 40 VV plus 13 or 39 HH cuts reached the internal callback. The failed frequency produced no recovery entry and no completed files. Skipped generations and repeated sampled rejection gained the missing discard message in the amended variant. Consumers that bypass the result API must invalidate partial output on any error.
* A three-frequency bistatic request failed at its second frequency after delivering 133 internal cuts in total. Recovery retained only the first frequency, 240 samples in 40 files. No third frequency ran. Reopening the recovery folder verified its inputs and the partial result. A two-frequency buffered desktop-path success produced both complete frequencies, with identical ordered fields after reopening.
* The separate resumable checkpoint API used the nonmonotonic sequence 1.01, 1.00 and 1.025 GHz. Interruption during replay left only 1.01 GHz. Resume computed indices 1 and 2. A second restart computed none. Truncating the middle disposable checkpoint caused exactly index 1 to be recomputed. Changing the input angle count invalidated all three. The uninterrupted, resumed, fully reused and regenerated results matched in order and field bytes across all 240 samples, including the saved HH generation 1 and replay count 26 in the middle frequency. The recovery folder and the reusable API checkpoint store have different contracts. A fresh desktop call does not automatically resume.

## Independent numerical and cost checks

Four dense-reference comparisons covered 640 complex fields and 320 solution columns, with the original dense operator and identical excitation verified per column. Clean and batch-2 replay monostatic outputs and clean and batch-1 rebuild bistatic outputs passed. Maximum physical backward error 1.83e−14 or less, equilibrated 1.54e−14 or less and normalized field difference at most 1.19e−12. The maximum estimated condition number was below 19,532. Existing limits remained 1e−12, 1e−12, 1e−10 and 1e6 respectively.

Two serial timing pairs in opposite order, solver seconds and process peak. No disk recovery or dense audit buffers during timing.

| Case | Kit median and range | Bounded median and range | Median RSS MiB, kit → bounded |
|---|---:|---:|---:|
| Clean | 3.23 (3.19–3.27) | 3.28 (3.26–3.29) | 157.3 → 157.2 |
| Batch-2 replay | 5.33 (5.30–5.36) | 5.13 (5.08–5.18) | 157.3 → 157.2 |

All timed outputs matched their corresponding audited fields byte for byte. No speedup claim. A rebuild and replay remain expensive. All 204 solver tests and nine focused tests passed. The 42 traces are 21 matched scenarios on two trees. Successful shared cases matched field and order hashes. Callback counts describe internal delivery, not rows published externally.

## Limits and next decision

The solver fixture is deliberately small. Tests did not cover process termination, power loss, network storage, Windows, concurrent recovery writers, GUI behavior, all streaming callback exceptions or API compatibility of custom exception subclasses. No evidence here establishes physical convergence. This investigation cannot catch residual error on an unobserved equation. See G2D-0028. Retain the integration hold and request independent review before changing production behavior.

CSV SHA-256 8446df41e079ed7d7a7b783d7041d1c288e5b018e2aea83a8b56b1cb3d0043ce
