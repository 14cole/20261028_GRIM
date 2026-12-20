# Disposable coordination rehearsal

Cloud-only test. All actors below are synthetic fixtures using temporary Git directories. No independent participant is credited with these events.

Run `python3 -B orchestration/tools/test_board.py` from a reviewed checkout. The suite uses a temporary local bare remote with only file transport and no network. There is no permanent test branch, queue item or issue notification.

| Check | Observed |
|---|---|
| Claim, progress, evidence, request, review, lead completion | Passed. Self-review, missing evidence, recycled submission as review and reopening completion rejected |
| Two Git clones | First push accepted. Stale second push rejected. Fresh checkout rejected obsolete event, accepted the current token after pause and resume, then pushed |
| Interrupted assignment | Earlier log retained. Stale at 24 hours. Other actor unable to assume the task |
| Revision replacement | Supersession with prior terminal digest accepted. Old revision rejected |
| Dependencies | Unfinished and cyclic prerequisites rejected |
| Input safety | Future timestamp, path traversal, unexpected command key, invalid actor, mutable and off-repo URLs rejected |
| Review stop | A change request prevented completion and automatic resubmission |

Initial clone exercise exposed a missing empty progress directory. The fixture now contains a tracked placeholder like the real branch. All seven checks passed after correction. No branch protection is simulated. This tests local guards and ordinary Git fast-forward behavior. The open enrollment tasks are the live independent test.
