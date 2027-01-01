Please bring the full-wave solver to a finish now. No new features, materials or options.

GRIM has a full-wave solver of its own in `main` (**Full wave** in the PO Solver tab). Yours is worth keeping for what that one can't do on a PC with 32 GB: finned vehicles 84 to 100 in long at 5 to 10 GHz, bare and coated, and real dielectric layers. Show that on bodies you haven't tuned for:

1. The four vehicles in `orchestration/reviews/accuracy_goal/drawings` on the branch `claude/pensive-thompson-qgtjro` (triangles in meters, nose toward +z). At 1.5 and 3 GHz compare with the finer solutions in `references` beside them, and at 1.5 GHz coated with those in `references_coated` (1.4+65j ohm on the body or all over). `full_wave.md` there explains the files. Goal: every look down to -40 dBsm within 3 dB. Weaker looks only have to stay below -40 dBsm.
2. One of these vehicles with one fin removed, so that only one mirror plane is left. Give time, RAM and disk at 3, 6 and 10 GHz, bare and coated all over with `GRIM_Backend/po/example/magnetic_100mil.csv` from `main`. Use two mesh sizes each, to show that the result has settled.
3. One finned vehicle with a real dielectric layer at 3 GHz, also with two mesh sizes.
4. Then write `HANDOFF.md` for a new session that will review the solver: what works, what doesn't, how to run it, the results of 1 to 3 with every miss, and which files are needed. Move experiments out of the solver's folder. Stop there.
