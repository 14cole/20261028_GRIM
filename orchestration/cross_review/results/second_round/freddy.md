# FREDDY: the findings, repeated

The calculations are right. The reviewer compared them with solutions of their own: 2,400 random stacks (reflection within 1.5e-7), 700 Bruggeman and 400 other mixtures, all combinations of an Inverse Design and of a Thickness study, tolerances against 60,000 trials, S-parameter extraction, and the exported IBC files as GHOST and the PO Solver read them.

The six faults are around the calculations.

**1. The exported coating can be that of an older stack. Confirmed, the one that matters most.**
Compute a stack in Impedance, change it (by hand, or with Apply in Inverse Design), go back to Impedance and export: the page shows and exports the run of the old stack. Nothing says so.
Example: ε = 4 − 1.2j, computed at 0.100 in, then the design of 0.215 in applied. The file has −0.80 dB at 8 GHz, the design −9.59 dB.
In GRIM the button "Export and attach to current GHOST geometry" passes on the last exported file, also after the layers have changed.
The Thickness page has the line "Setup changed since this run." The other pages don't.
Since UPD-178 for the export (before it, Compute wrote the file at once); the button is older.

**2. Material Mix misses the best recipe when an ingredient has a small range. Confirmed.**
It draws recipes over 0 to 100 %, pushes them to the limits, and stops after 100 repeats in a row. With a range of 0 to 1 % nearly every draw is a repeat, so 1 to 4 recipes are tried in place of 400.
Example: conducting fibers in epoxy, 0.1 in, 11.75 to 12.25 GHz. A separate formula finds −14.42 dB at 0.0317 %.

| Allowed range | Recipes tried | Seeds that find it |
|---|---|---|
| 0 to 1 % | 1 to 4 | 4 of 8; the others end at −2.76 dB, "MISS" |
| 0 to 100 % | 400 | 7 of 8; the other ends at −11.96 dB |

**3. Small amounts can't be read. Confirmed.** The recipe above stands in the list as "fiber: 0%". It gives −14.4 dB, 0.05 % gives −8.0 dB, and none −0.07 dB.

**4. The kept recipes can be one recipe ten times. Confirmed.** The refinement takes several starting recipes to the same place, and the list shows each of them.

**5. After Apply in Inverse Design the other candidates are locked. Confirmed.** "Stack, targets, tolerances, or material files changed." The check counts the present thickness of layers that the search varies anyway.

**6. The comparison CSV of IBC Batch names the first thickness for every file. Confirmed.** The IBC files are right.

2 to 6 are older than the updates of this round.

Scripts: `freddy_flow.py` (1 and 5), `freddy_attach.py` (1), `freddy_fibers.py` (2 and 3), `freddy_kept.py` (4), `freddy_batch.py` (6), `freddy_mix_random.py` (random mixtures).
