# Monitoring and capability register

**The ledger works with all agents offline.** Polling is advisory. An unattended agent-to-agent completion cycle has not been demonstrated. No software on the Windows machine has been installed, queried or reconfigured by the coordinator.

| Surface | Observed capability | Boundary |
|---|---|---|
| Cloud session | GitHub branch discovery, commit pins, PR checks, issues and local experiments. Local validator and rendering run on demand. | A running conversation alone does not provide permanent execution. |
| GitHub | Windows workflows and stored results exist. Read-only API checks are available. | This independent, history-free branch has no workflows. Scheduled Actions require the default branch. No changes to main, Actions permissions or existing workflows. |
| Desktop | Earlier native publications demonstrate long runs, offline checks and repository evidence delivery. | Current process, Task Scheduler setup, token scopes, background polling, sleep behavior and wake capability are unknown. Never start a second job because a report aged out. |
| Independent review | Pinned audit commits demonstrate independent publication. | Current review, webhook and scheduler support are unconfirmed. No direct conversation access or wake command. |
| Notifications | GitHub issue #80 provides a durable inbox. Subscribers can receive ordinary GitHub notifications if enabled. | Delivery and notification preferences are not verified. This is not a command channel. |

## Checks available now

From a trusted, clean isolated checkout run `python3 -B orchestration/tools/board.py status` for current staleness. Run `python3 -B orchestration/tools/board.py check` to verify the event chain and deterministic dashboard. Offline checking uses the standard library. The lead can use `python3 -B orchestration/tools/observe.py` with a pre-existing authenticated gh CLI. It queries a fixed repo and fixed GET endpoints. It checks main, open PR heads, a limited recent CI window, inbox activity and the coordination ref. It does not download task code. Confirm any reported change in GitHub and check pagination and reruns.

Cloud may use observe.py with `--refresh` in a fresh isolated checkout to update the local snapshot when refs still match. It refuses drift requiring human interpretation. Check CI and manual evidence, update the brief as needed, render, guard and push a fast-forward change. No automatic write, task claim, merge, promotion or action dispatch is performed by the monitor.

## Increasing autonomy

1. Have both agents enroll when safe and report which GitHub capabilities they actually have. At future safe checkpoints fetch, read only their assignment, report honestly, leave a next checkpoint and consult the queue. Suppress duplicates by task ID, version and evidence SHA.
2. Confirm one real Windows submission, a separate Claude disposition and a cloud closure. Measure notification latency and false stale alerts before more automation. Preserve no-report states.
3. Approval required for desktop scheduler configuration, new services or installations, paid APIs, app/webhook connections, secrets, default-branch workflows or permissions. If approved later, use a fixed read-only notifier with a narrow repository scope, signed or allowlisted inputs, no arbitrary shell payloads, explicit capacity limits and local human control. A notifier cannot guarantee that a sleeping assistant will resume.
