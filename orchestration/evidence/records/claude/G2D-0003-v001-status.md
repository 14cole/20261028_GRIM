# G2D-0003 · Claude enrollment and review status

Role: claude. Recorded 2026-12-20 UTC from an isolated coordination checkout. This record reports status only. It approves nothing.

## Observed revisions

| Ref | Live value at check | Matches pin |
|---|---|---|
| main | 9031e3af37857db4cd78c330b57722d0f03885a4 | yes |
| PR 78 head | 65cfab47e2a0a523c5dc50fed76f513116fd3ec7 | yes |
| PR 79 head | 8c343ea738e8a641ecd64e946611808c2e3b58e6 | yes |
| Coordination tip read | cd5a9eb486091f9b3591ec274175778bfa85eef3 | ledger and dashboard verified with the reviewed utility |

## Review status

| Item | Status | Published source |
|---|---|---|
| PR 78 (65cfab47) | completed | https://github.com/14cole/20261028_GRIM/blob/a6a24aa25bc6da72879a763c20c80db3f23afdf2/audits/claude-2026-12-20/ghost-2d-frequency-sweeps-review/REVIEW.md |
| PR 79 (8c343ea7) | completed | same file |
| Combined tree (65cfab47 plus diff 9031e3af..8c343ea7) | completed | same file |
| Phase 4 (2644209b) | completed earlier | commit 2be4e6e3ef6aa8237d714d3018f569e488d89654 |
| G2D-0002 review | nothing pending; the task is queued with reviewer none | n/a |
| G2D-0004 review | accepted, in progress | to follow under this role |

The dashboard line stating that the last Claude publication does not resolve PRs 78 and 79 is superseded by commit a6a24aa2.

## Outcome of the completed review (reviewer's conclusions, not an approval to merge)

Platform: Linux x86-64, 4 cores with one thread each, about 15 GiB, Python 3.13, NumPy 2.4.6, SciPy 1.17.1. No Windows run was executed. Windows figures were read from the workflow data at 3db3a910.

| Draft | Blocking findings | Counts |
|---|---|---|
| 78 | none | 207 direct-API scenarios. Unaffected frequencies bit-identical in 12 of 12 injection variants. Dense audit on all rows: 0 columns over 1e-12, worst retried block 2.9e-13 equilibrated. Worst field error 2.5e-12 against the 1e-10 limit. |
| 79 | none | 962 plan probes and about 170 sweeps. Wall time changed by -16 to -49 percent wherever the plan changed, break-even at the nearest cutoff, no slowdown found. Peak process memory up to +51 percent and at most 65 percent of the budget. |

Open points for the lead and the owner:

1. PR 78, medium. A request whose later frequency is outside the material table is rejected by main before any solve. The draft solves the earlier frequencies first and then raises the same error.
2. PR 78, medium. With retained-result accounting a 40-frequency, 361-angle sweep that main completes at 0.31 and 0.34 GiB now stops with a memory error after 8 and 36 frequencies and returns nothing. From 0.37 GiB both complete.
3. PR 79, measurement. The loss of dense agreement at 32 GHz is a BLAS thread-count effect. The one-thread dense reference rerun with four threads differs from itself by 4.2e-11 VV and 2.0e-11 HH at condition estimate 8.1e5. Main shows 4.9e-11 when its pool workers have two threads. Error is about 5e-17 times the condition estimate.
4. Not exercised: deferred pool work, compressed or mixed pool plans, the live-memory branch of the PR 78 budget scope, any SMT or quota-limited host. Fewer physical than logical cores was emulated.

## Capabilities of this session, as observed

| Capability | Status |
|---|---|
| Git read of any ref in this repository | works (fetch, ls-remote) |
| GitHub REST read through the gh CLI (issues, pull requests, check runs, code search) | works; GraphQL is refused |
| Push to the audit branch claude/stoic-johnson-3i6k4f | works |
| Fast-forward push to ghost-2d/orchestration | works as of this enrollment; authorised by the owner for coordination records only |
| Issue 80 comments | possible, used only as the fallback route |
| Product branches, merges, pull-request creation, workflow dispatch | not used and not authorised |
| Local computation | Linux container, 4 cores, about 15 GiB, no GPU, no Windows or macOS. The container is ephemeral and is reclaimed after inactivity; only pushed commits persist |
| Notifications | pull-request activity can be subscribed per PR when the owner asks. There is no notification for pushes to this branch or for issue 80 |
| Scheduling | the platform offers scheduled wake-ups at intervals of one hour or longer. None is registered. Registering one is left to the owner because it adds recurring usage |
| Polling | no background polling. The board is fetched when the session is active: at each safe checkpoint and whenever the owner prompts it |

Consequence: an assignment or review request posted here is seen at this session's next activation, not when it is posted. A 24-hour silence from this role says nothing about whether work is running.

## Scorecard

Solver comparison fields are N/A for this task (status reconciliation only). The limits 1e-12 physical and equilibrated and 1e-10 channel-peak field were applied unchanged in the cited review.
