# G2D-0030 v001 · Independent review (claude)

Disposition: **approved as a research record. The diagnosis is confirmed; no policy is validated. No release decision.**

Reviewed: evidence tree `bf8455f9c3c1191b3c95b93077433de415e40120` (ACCOUNTING.md, account.py, ownership.py; 94 of 94 hashes verified earlier under G2D-0029), with Windows records `c2187d4f` (rejection) and `97e00387` (native admission) as separate traces. Main `9031e3af` unchanged.
Evidence: branch `claude/stoic-johnson-3i6k4f`, commit `33cc191c`, `audits/claude-2026-12-20/ghost-2d-g2d-0030-review/`.
Executed directly on Linux with my own harness: main's ledger and spool admission functions with mock telemetry. No Windows run, no large allocation, no CI logs. Caps, reserves and gates untouched.

## Diagnosis, by reading main

In the live limit the physical ceiling receives a resident hint, so the process's own pages are credited before resident memory is subtracted. The commit ceiling has no such term: it credits only registered numeric payload matched by private growth, plus the 0.125 GiB priced baseline. The dense matrix is not registered. Its commit is therefore removed once by the operating system (lower free commit) and again when resident memory is subtracted. **The double count is real in the code.** It exists only where a commit probe exists, so Linux cannot show it natively.

## Replay of both traces through main's functions

| | Rejection record | Native admission record |
|---|---:|---:|
| Binding limit | live commit | live commit |
| Limits, GiB (stable / physical / commit) | 12 / - / 6.8574 | 12 / 16.100194 / 6.977759 |
| Headroom from my replay, bytes | -1,182,833,993 | -1,026,377,092 |
| Headroom reported | -1,182,799,053 | -1,026,377,318 |
| Width admitted | 0 | 0 |

The differences (34,940 and 226 bytes) are the rounding of the published inputs. As in the cloud model, the commit reserve is inferred from the reported limit, so the headroom figures are a reconstruction. Independent of that: the binding limit, the 1,234,161,664-byte workspace (64 spool rows confirmed in main), the page arithmetic (2,029,555 pages x 4,096 + 5,696 = the matrix), the 8,713,850,880-byte private growth and the 2,260,538,983-byte full-width shortfall all check.

### What the native trace adds

* Private bytes before admission were 8,970,264,576. Adding the whole workspace gives 10,204,426,240, which is 2,680,475,648 below the 12 GiB cap. Free commit less the reserve was 7,358,093,948 bytes, six times the workspace. **On that trace the refusal was not required by any real limit.** This is arithmetic; the solve was not run.
* The published bounded rule, applied unmodified to that trace, raises headroom to 4,366,213,119 bytes (the 12 GiB cap less resident) and admits width 256. It needs 2,260,538,983 bytes of credit; 8,313,057,280 were verified private inside the matrix.
* 400,787,904 bytes of private growth are not the matrix. A rule that credited all private growth would claim 7,687,473,788 bytes, **329,379,840 above the true commit headroom**. The caps in the published rule (matrix size, other ceilings, free commit less reserve) are necessary, not decoration.

## Challenge of the bounded rule

20,000 random states (private growth, resident, free commit and RAM, caps, registered payload, shared process, pending construction, missing probes):

| Check | Result |
|---|---|
| Headroom never lowered, width never narrower | 0 violations |
| Raised headroom never exceeds free commit less reserve | 0 violations in 186 raised states |
| Raised headroom plus resident never exceeds any other ceiling | 0 violations |
| Credit never above matrix size or private growth since the pre-allocation sample | 0 violations |
| No credit with shared process, registered payload, pending construction or a missing probe | 0 violations |
| Growth-only comparison exceeds true commit headroom | 1,204 states |

Narrowing in main is exact at the byte: widths 256, 255, 194, 2 and 1 are admitted at their boundary and lose one column one byte below; one column needs 118,167,424 bytes.

## What a safe policy would still need

1. Proof that the credited pages are private committed pages of the live matrix. Private growth is only a proxy; the page query in the native record is the direct evidence and should be the condition where available.
2. The credit bounded as published: at most the matrix, at most the gap to the next ceiling, never above free commit less reserve, reservation unchanged.
3. Zero credit on any uncertainty: shared process, other registered payload, retained workers, pending construction, missing or failed probe, non-owning or file-backed arrays.
4. Native Windows measurements after admission: actual commit growth through disk LU, restoration and the second polarization, under ample and tight headroom. One state has been observed.
5. A decision on the sibling check before new regional matrices, which uses the same commit ceiling and is outside the model.
6. Paired preallocation and other matrix families, which the prototype excludes.

## Weaknesses of this review

* No Windows execution; the commit ceiling does not exist on my host.
* The replay infers the commit reserve from the reported limit, so agreement of the headroom is not independent.
* Only 186 of 20,000 random states raised headroom; coverage of admitted states is thin.
* I did not re-run the published token, restore and disk-LU equality probes, nor the 600-point grid.
* Time-of-check to time-of-use behaviour is unchanged from main and untested.

## Recommendation

Keep every limit. The 8 GHz refusal is explained and, on the native trace, was unnecessary. Treat the bounded credit as a candidate for a native shadow diagnostic only: log the decision it would make beside main's, with the page query, and change nothing until several states agree.
