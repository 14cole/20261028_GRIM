# Review plan: PR 25 (71038f0) then PR 26 (6d6ad0d), base main 043e9c8

Recorded before reading the diffs' tests or Codex's raw result files. I have read Codex's REPORT.md (443d391).
Host: one Linux container, 4 CPUs, about 15 GiB. No Windows, no Slurm, no 32 GB host.

## PR 25, batch Dense forecast
Fixtures (mine): conductor pentagon 10,000 panels at 2 GHz; S-shaped magnetic thin layer 6,000 panels at 9 GHz.
1. `predict_2d_resources_many(..., submission_planning=True)` on base and PR: the Dense entry must carry a Dense model label and a figure
   no smaller than the Dense phase estimate; the Compressed entry must not change. Pass: both hold on both fixtures.
2. Without submission planning, and through the desktop planner (`select_backend`), candidates must be unchanged base vs PR.
3. A fixed-Dense batch worker must see its booked RAM, not the host's: read the code path, run the PR's tests, and run one real small
   job through the local batch driver if it can be driven here. Pass: an optional partner matrix is refused when the booking cannot hold it.
4. Full test suite on the PR tree. Pass: no failures.
Verdict: accept if 1-4 pass; revise with a reproducer otherwise.

## PR 26, fully nonlocal thin layers prefer in-memory Dense
Held-out fixture (mine, not S-shaped, not Codex's ring or strips): an open two-turn spiral magnetic film, about 5,100 panels (10,200 unknowns),
fixed P1 mesh, 180 angles, both polarizations.
1. Automatic on PR selects Dense with the residual in RAM; fields equal explicit Dense to 1e-10; complete time and peak RSS recorded
   against base Automatic (tiled Compressed) on the same host. Pass: selection as claimed, fields agree, PR is not slower than base.
2. Exclusions, each must select exactly what the base selects: conductor at 10,000 unknowns; the same film with permeability 1
   (one local channel); the film under a budget that does not admit in-memory Dense; explicit `compressed`; explicit disk storage.
3. Two-frequency sweep through `run_fresh` with Automatic on PR: record funded workers, reservations, peak process-tree RSS against
   the budget, retries. Pass: completes, peak within budget plus 0.5 GiB per interpreter, fields equal serial to 1e-10.
4. Full test suite on the PR tree.
Verdict: accept if 1-4 pass; revise with a reproducer otherwise. Timing claims are single runs on one host.

## Conductor cutoff (my earlier item 5)
Reproduce Codex's slotted-comb counterexample at 6,000 panels if its generator is public: Dense vs Compressed, same host, both orders.
If Dense wins there, I withdraw the proposed 6,000 limit.
