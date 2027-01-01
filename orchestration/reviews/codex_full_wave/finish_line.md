Please bring the full-wave solver to a finish now. No new features, materials or options.

GRIM already has a full-wave solver in `main`. Yours is worth keeping for what that one can't do on a PC with 32 GB: finned vehicles 84 to 100 in long at 5 to 10 GHz, bare and coated, and real dielectric layers. Please show that:

1. Solve the four vehicles in `orchestration/reviews/accuracy_goal/drawings` on the branch `claude/pensive-thompson-qgtjro` at 1.5 and 3 GHz. Compare with the finer solutions in `references` and `references_coated` beside them (`full_wave.md` there explains the files). Goal: every look down to -40 dBsm within 3 dB. Weaker looks only have to stay below -40 dBsm.
2. Remove one fin from one of them, so that only one mirror plane is left. Give time, RAM and disk at 3, 6 and 10 GHz, bare and coated, each with two mesh sizes.
3. Solve one finned vehicle with a real dielectric layer at 3 GHz, also with two mesh sizes.
4. Then write `HANDOFF.md` for a new session that will review the solver: what works, what doesn't, how to run it, and the results of 1 to 3 with every miss. Then stop.
