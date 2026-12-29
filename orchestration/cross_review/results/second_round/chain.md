# From tab to tab, PPT and the Python tab: the findings, repeated

Level and phase hold at every handover: FREDDY to GHOST, GHOST to Plotting and Assembly, PO Solver to Assembly and Plotting, CEM Tools, exports and imports, and the scripts of the Python tab. The faults below lie where data leaves GRIM or a report is written.

**1. Export as PIO mirrors the range of data that declares exp(−jωt). Confirmed.**
A file that counts its phase as exp(−jωt) is saved to PIO as it is, and a PIO file can't say so. Read back, a point at −14 to −16 in down-range stands at +14 to +16 in. The PTM export conjugates such data and says so. (`save_pio` in `io/pioneer.py`.)

**2. The recorded script gives another result than the window when a file was replaced under its name. Confirmed.**
Two files of one name were combined in the window, the second one saved over the first. The script loads the present file twice: 0.0 where the window shows 0.1.

**3. After Clear, the recorded script loads a table with the wrong frequency unit. Confirmed.**
A CSV in MHz, then **Clear** in the Python tab, then a plot: the new script loads the file without the units chosen in the import window, so that 400 to 500 MHz become 400 to 500 GHz.

**4. A cut made with Mask Cut is missing from the recorded script without a word. Confirmed.**
The script then loads the cut's saved file. Smaller: exports as CSV, PIO and PTM and typed axis limits are left out without a comment.

**5. A Plotting figure in the deck is never marked as outdated. Confirmed.**
The deck marks figures whose data have changed. Those added from the Plotting tab name no source, so they never get the mark. (`reports/deck.py`, `add_figure_to_deck`.)

**6. Exceedance reports can warn of clipped samples that aren't there. Confirmed.**
"Fixed vertical-axis limits clip 3 of 189 plotted samples": rounding makes a share 100.0000000000004 %. It happens for 29 of 68 numbers of samples.

**7. The README describes a CDF report type that the window doesn't offer. Confirmed.**

Points 1 to 4 went to the Plotting session, 5 to 7 to the PPT session.

Scripts: `chain_pio.py` (1), `chain_same_name.py` (2), `chain_units_after_clear.py` (3), `chain_mask_cut.py` (4), `chain_deck_figure.py` (5), `chain_exceedance.py` (6). They make their own files (`win.py`).
