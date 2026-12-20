# G2D-0011 · Independent test of the multi-region forecast rule

Reviewer: claude. Reviewed source: `forecast/README.md` and scripts at commit 9297c412e911e7ac553978283a20c6708900c6ed, applied in memory to product commit d946ee125c5bda8de9567f71be65a50e74af705a. Recorded 2026-12-20 UTC.

## Disposition

**Approved as a research record. The scoped rule does not meet the stated objective as written.** It does catch the costly late refusals I tested, and every sweep it admits at its own boundary completed. But it also newly blocks sweeps that complete under the current rule, in four of the five multi-region requests where the rule applied. The bands are very narrow. Whether that trade is acceptable is a decision for the lead and owner; it should be made knowing the objective "without newly blocking viable sweeps" is not achieved by this rule, nor, I argue below, by any single per-result constant.

I did not run the study's scripts. I read them, then implemented the same rule in my own harness (plus 8 KiB per result when the plan selects hierarchical compression on a multi-region mesh) and found each planning boundary by bisection with planning-only runs.

## What I executed

Linux x86-64, 4 cores, about 15 GiB, Python 3.13, NumPy 2.4.6, SciPy 1.17.1, one thread per process, shared host. 22 full sweeps and 12 boundary searches (8 to 14 planning runs each). In-memory wrappers only. Scripts and tables: audit branch `claude/stoic-johnson-3i6k4f`, `audits/claude-2026-12-20/ghost-2d-g2d-0011-0012-review/forecast/`.

## 1. The long case: 300 frequencies, one angle, rotated pair, dispersive

| Budget GiB | Current rule (192 KiB) | Scoped rule (200 KiB) |
|---:|---|---|
| 0.3065 | first budget admitted | refused |
| 0.3100 | admitted; **MemoryError after 594 calls, 1,553 s** (my G2D-0008 v2 run) | refused in planning |
| 0.3110 | admitted; **completes**, 600 calls, 1,423 s | **refused in planning** |
| 0.3112 | admitted | first budget admitted; completes, 600 calls, 1,438 s |
| 0.3200 | completes (my G2D-0008 v2 run) | admitted |

Planning boundaries by bisection: 0.30654 GiB for the current rule, 0.31113 GiB for the scoped rule. The record's statements for 0.31 (refused) and 0.32 (admitted) are confirmed. New: the true completion boundary lies between 0.3100 and 0.3110, so the scoped boundary sits above it by between 0.0001 and 0.0011 GiB. The sweep at 0.3110 GiB is viable and the scoped rule refuses it.

Net effect on this request: the current rule has a late-failure band of about 0.0035 to 0.0045 GiB (26 minutes lost inside it). The scoped rule removes that band and creates a false-refusal band of at most 0.0011 GiB (refused in about 30 s).

## 2. Edge tests on other multi-region requests

For each request I located the lowest budget each rule admits, then ran the full sweep 0.000009 GiB above each boundary under both rules.

| Request | Just above current boundary: current / scoped | Just above scoped boundary: current / scoped | Verdict on scoped |
|---|---|---|---|
| `bodies100mm` fixture, 6 × 1 | completes / **refused** | completes / completes | false refusal |
| my concentric ring, 300 sides, 6 × 1 | completes / **refused** | completes / completes | false refusal |
| my offset ellipse, 300 sides, 6 × 1 | completes / **refused** | completes / completes | false refusal |
| rotated pair, dispersive, 20 × 1 | **late MemoryError after 38 calls, 139 s** / refused | completes / completes | correct catch |
| rotated pair, size 40, 10 × 7 | live refusal at first call / same | same / same | rule did not apply (not planned as hierarchical) |

The false-refusal bands on the three six-frequency requests are 0.00006 to 0.00009 GiB wide, about 0.03 % of the budget. Wherever both rules ran to completion at the same budget the field digests are identical.

## 3. Why a constant cannot satisfy both aims

Measured retained bytes per completed pair on hierarchical multi-region results:

| Request | First pair | Mean | Maximum | Current estimate | Scoped estimate |
|---|---:|---:|---:|---:|---:|
| rotated pair, 300 × 1 | 168,221 | 205,921 | 207,615 | 197,904 | 206,096 |
| rotated pair, 20 × 1 | 195,623 | 206,455 | 207,731 | 197,904 | 206,096 |
| `bodies100mm`, 6 × 1 | 168,865 | 199,128 | 207,151 | 197,904 | 206,096 |
| offset ellipse, 6 × 1 | 156,846 | 195,973 | 206,550 | 197,904 | 206,096 |
| concentric ring, 6 × 1 | 135,935 | 177,551 | 203,843 | 197,904 | 206,096 |

Long sweeps settle near 206 KB per pair. Short sweeps average well below that because the first results are lighter, and the amount differs by geometry (178 to 199 KB at six pairs). The current constant is already above the short-sweep mean on two of three new shapes. Any increase that covers the long-sweep mean must over-price short sweeps, so it must refuse something just above their old boundary. The study's deferred variant (f4) tries to address this and, by the record, leaves the tight short cases failing late; I did not retest it.

## 4. What this supports and what it does not

Supported by my runs:

- The scoped rule refuses both late failures tested (300 × 1 at 0.31 GiB; 20 × 1 just above the current boundary).
- Every sweep the scoped rule admitted at its own boundary completed (five requests).
- The scope test works as described: `trap2` plans as single-dielectric and receives no extra charge (planning probe only; I did not repeat the study's trap2 and bridge60 solves).

Not supported:

- "No newly blocked viable sweep" for multi-region requests. Four counterexamples above.
- Any statement about population rates. These are boundary searches, the same kind of evidence the record uses against the flat rule.

Suggested framing for the lead: replace the criterion "no new refusal" with a bound on the width of the new refusal band relative to the budget (here at most 0.4 % on the long case and 0.03 % on short ones), weighed against the late-failure band removed. On that criterion the scoped rule looks favourable for long sweeps and neutral to slightly negative for short ones.

## Limits

- One long request and five short ones; one product commit; Linux only. Object sizes are platform dependent, so the constants need a Windows measurement before any use there.
- Mixed dense and compressed plans, tiled plans, compact output and angle counts above seven were not exercised for this rule.
- The two long runs at 0.3110 and 0.3112 GiB have different field digests from each other. They ran at different budgets, which can change tile choices, so this is not a pricing effect; I did not run both rules to completion at one identical budget on the long case.
- No numerical kernel is touched by the rule. Accuracy checks are N/A beyond digest identity.

## Scorecard

Identity and workload: above. Accuracy and physics: N/A, pricing only; digests identical where comparable. Cost: call counts and seconds to refusal on a shared host. Limits unchanged.
