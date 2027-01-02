# Full Wave: less memory and less time at the same accuracy

**State: not started. It begins when the [board](https://github.com/14cole/20261028_GRIM/issues/81) says that both updates of Full Wave are in `main`:** the corrections for long bodies and the packed matrix. They change most of what would be measured.

The owner wants a thorough study of what Full Wave computes and what it costs: less memory (RAM) and less time from **Solve** to the finished file, without giving up accuracy. Codex investigates, and so does a Claude session that has built no part of Full Wave. Neither reads the other's branch or comments until both reports are in. Then each reviews the other's. The orchestrator repeats what holds and puts one list before the owner, who decides what is built.

## What it has to serve

- One desktop PC with 32 GB, about 26 GB of it free, and 4 to 16 cores. Windows first, Linux too. No graphics card.
- Closed vehicles 84 to 100 in long with thin fins and sharp edges, from 1 to 10 GHz, bare or coated all over or in part.
- From a few hundred to several thousand looks, from one frequency to about 40.

## What may not change

1. **Accuracy.** The owner's goal is every look within 3 dB down to -40 dBsm, and weaker ones below -40 dBsm.
   - An idea that keeps the equations and the triangles is held against a strict solution of the same triangles: the whole matrix, or the packed one at a tenth of its tolerance and with 32 bits per number. No look at -40 dBsm or more may lie more than 0.3 dB from it. Measure `main` against it, too. It scatters a little itself, and that must not count against an idea.
   - An idea that changes the triangles, the equations or the solved looks: it has to be right at least as often as `main` in every case below. That means looks missed, looks more than 3 dB off and looks within 1 dB. One or two looks can be scatter. Show that with moved triangles then.
   - Report an idea that is less accurate, but don't recommend it.
2. **The window.** Nothing new in it. If an idea needs a choice, the solver makes it.
3. **What GRIM needs to run:** Python, NumPy, SciPy and the library in C that comes with it, for Windows and Linux. Anything else needs the owner's yes. Name it as such.
4. **How long it stays maintainable.** Count the lines of code that an idea adds.

## How to measure

[`measure.py`](../reviews/full_wave_efficiency/measure.py) solves the way the tab does and prints the time, the time of the processors, the most memory of all its processes together, and how far the field is from the right one. Both of you use it, so that the numbers can be put side by side. [Its page](../reviews/full_wave_efficiency/README.md) has the cases and where the right fields come from.

- Before and after on the same computer with nothing else running. Say which processor, how many cores and how much memory it has.
- Take the middle of three runs for anything below 10%.
- Memory is the most that the run held at any time, not the size of the matrix.
- Gains don't add up. Measure your best ideas together in one run of each case.

## Your investigation

1. **Measure first.** Where do the time and the peak of the memory come from, in a small, a large, a coated, a many-look and a many-frequency run?
2. **Make your own list of ideas** and estimate from step 1 what each could save at most. Begin with the largest. Only then read "Places to look" at the end of this page.
3. **Try each one** on a branch of your own, `codex/full-wave-efficiency` or `claude/full-wave-efficiency`, from `main`. A trial may be rough, its numbers may not.
4. **Try to break the accuracy** of what you would recommend, with bodies that it wasn't made for. The scripts are listed on the page of `measure.py`.
5. **Stop** when you have looked at every part that takes more than 5% of the time or of the peak memory in any case, and nothing left on your list promises more than 10%.

Change nothing in `main`, and open no pull request.

## Report

One file, `FULL_WAVE_EFFICIENCY/REPORT.md` on your branch, and one short comment on issue 81 that links to it:

1. Where time and memory go today.
2. Every idea that you tried in one table: gain in time and in memory for each case, how far the field moved, lines of code, what can go wrong, and your verdict.
3. For each one that you recommend, a patch against `main` and the commands that repeat its numbers.
4. All recommended ones together.
5. What you didn't look at.

The repository is public. Leave out personal paths and anything about the owner's work.

## Cross review

When both reports are in, each takes the other's:

1. Repeat the numbers of every recommended patch on your own computer, time, memory and accuracy.
2. Look for a body, a coating or a frequency where it does harm.
3. Check what it would do on Windows and on a computer with 16 cores.
4. Say of each one: confirmed, confirmed with limits, or not confirmed, and why. Say which of two similar ideas is better, also if it isn't your own.

One comment on issue 81. New ideas go into a list at its end, not into this round.

## Already tried, with the numbers on record

- **A fast multipole method with an iteration from zero for each look:** [too many steps with the accurate equations](../reviews/full_wave_long_bodies/README.md). An even mix of the electric and the magnetic equation needs few steps, but it is less accurate.
- **A share of the magnetic equation** in place of the cure for ringing currents: less accurate on long bodies, same page.
- **Graphics cards:** the owner has dropped them.

## Places to look

Read this only after you have made your own list. The numbers come from a trial outside GRIM, four cores, the finned rocket of bare metal at 10 GHz with 134,580 unknowns: 27 minutes and at most 11.4 GB.

- **The entries of the matrix** take more than half of the processors' time for the packed matrix. Are all of them needed? Can the code for each be faster?
- **The number of unknowns.** Triangles are 0.22 wavelengths wide everywhere but at edges, tips and in coatings. Could they be larger somewhere, or carry more than one unknown per edge?
- **Mirror planes.** In quarters the same rocket took about 12 minutes and 5.2 GB. Meshes from CAD are often not exactly symmetric.
- **Many looks.** Each look is solved, however close they lie.
- **Many frequencies.** Every frequency starts from nothing.
- **The packed matrix:** its tolerance, its cuts and parts, a rougher one with a correction afterward. It keeps its thin matrices in 16 bits, and that is right only because they are turned first ([the numbers](../reviews/full_wave_long_bodies/README.md)). So test the tolerance and the storage each by itself, and on a body at 6 GHz or more: at 3 GHz the fault of the first version didn't show.
- **The peak of the memory** is more than twice the packed matrix.
- **The ringing currents** take a fifth of the solution at 10 GHz.
- **Small runs:** what the start of the processes, the time estimate, the triangles and the end cost.
