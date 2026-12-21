# G2D-0035 · What the new Windows counters establish

[Native record](https://github.com/14cole/20261028_GRIM/blob/97e00387c1d21fb8a814eec97160e835fec27144/orchestration/evidence/records/windows/G2D-0019-v001-admission.md) · [Earlier model](https://github.com/14cole/20261028_GRIM/blob/bf8455f9c3c1191b3c95b93077433de415e40120/ACCOUNTING.md) · [Descriptor experiment](scripts/commit_trace.py) · [Cases](raw/account.json)

**Keep the original refusal until the accounting assumptions are verified.** Private pages in the operand are evidence of existing commitment. They do not establish when the pages were charged, whether a reservation accounts for them elsewhere or that LU will finish. The new native trace resolves whether a large committed allocation existed at refusal. A second campaign measuring only process growth would add little.

## Two observations, separate arithmetic

Both diagnostics exercised 8 GHz, 22,794 unknowns, a 12 GiB cap and width 256. They sampled different live conditions. Never substitute one run's free commit into the other's calculation.

| Bytes | Earlier observation | Later native trace |
|---|---:|---:|
| Net workspace available | −1,182,799,053 | −1,026,377,318.4 |
| Required at 256 columns | 1,234,161,664 | 1,234,161,664 |
| Additional whole bytes for full width | 2,416,960,717 | 2,260,538,983 |
| Additional whole bytes for one column | 1,300,966,477 | 1,144,544,743 |

The later trace measured process private bytes increasing from 256,413,696 to 8,970,264,576. The operand occupied 8,313,062,976 bytes. Exactly 2,029,555 whole pages at 4,096 bytes gave 8,313,057,280 committed private bytes inside that buffer. The 5,696 edge bytes are excluded. Never add the page count to the growth measurement. No recovered fields were returned in the observed failure.

## Offline sensitivity test

The script calls the pinned, unchanged `factor_workspace` and `admit_spool` with a size descriptor and an isolated copy of the plan. It supplies synthetic headrooms to that one check only. No live gate is bypassed in a solve. No 8 GiB matrix was allocated. Each allowed width is checked independently against 192 × 22,794 bytes per RHS plus the fixed workspace.

One deliberately conservative **conditional** overlap model subtracts the larger of entry private memory and immediately pre-allocation private memory from both the later private counter and the whole-page count. Keep the smaller nonnegative result. This treats all of the earlier charge as potentially overlapping the buffer. The starting paid baseline is already within the deduction. Bound any increase by remaining independent physical, stable and scheduler limits and free commit after reserves. Refuse to infer credit on a shared process, missing or inconsistent probes, unverified buffers, workers, registered payload, pending allocations or an unrelated binding ceiling. The arithmetic assumes comparable counters and exclusive, continuous ownership. The model cannot prove these conditions.

* With only the entry reading, the hypothetical bound is 8,056,643,584 bytes. The 12 GiB ceiling would limit revised net space to 4,366,213,120 bytes. This what-if permits width 256.
* With a required immediately pre-allocation reading, **the actual record is incomplete**. The conservative result stays refused. For the observed page count, the full-width boundary in this model is 6,052,518,297 bytes immediately before allocation. A hypothetical 5 GiB reading permits 256 columns, 6 GiB permits 166, 8 GiB permits none.
* In 1,750 constructed combinations 1,558 preserved width, 144 increased to a partial width and 48 increased to full width. Nineteen controls preserved refusal. Six width boundaries passed immediately below and at the transition. The grid is a sensitivity analysis. It cannot estimate incident frequency. An early variable-name error was corrected before the full grid was run.

## Disposition

No new Windows work is assigned here. Check whether a counter immediately before **this allocation** and a live buffer identity are already preserved in the local trace. If a later focused replay is warranted, combine these with the existing complete-page measurement and a fresh independent headroom sample. Any original view, overlap, worker change, restored buffer or differing accounting epoch requires explicit treatment. A new policy would need independent review, direct admission tests on native Windows and completed factorization and residual checks. The current desktop schedule remains intact.
