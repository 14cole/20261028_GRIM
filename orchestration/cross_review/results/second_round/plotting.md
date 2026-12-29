# Plotting and ISAR: the findings, repeated

Sweeps, statistics, Hold, the composite and delta maps, RF Compare and images of even sweeps are right: levels and places of point targets agree with the exact field. The faults concern sweeps with uneven steps.

**1. Mask Cut writes wrong levels when a part of the sweep has finer steps. Confirmed, the one that matters most.**
A sweep with 0.25° steps in one part and 1° in the rest, as after joining a detailed sector. Two targets, one inside the rectangle:

| | Should be | Mask Cut |
|---|---|---|
| Include, level of the target inside | 0 dB | −12 to −14 dB |
| Exclude, what is left of it | −33 dB or less | −2 dB |

Longer sweeps are less wrong: 60, 90 and 120° give −9, −6 and −4 dB, a full circle −0.7 dB. Uneven frequency steps give −4.6 dB. The step of a sweep is taken as the median of the smaller half of its steps, and steps above 2.5 times that count as gaps.

**2. False spots in an area that is called unambiguous. Confirmed.**
For the same reason: a false spot of −11 dB beside the target in ISAR and −5.5 dB in the composite image, inside the area that the panel calls unambiguous.

**3. Two passes over the same sector, 0.1° apart, are refused or fall apart. Confirmed.**
Joined, they give "41 panels" instead of one image, or images made of two looks each.

**4. With Hold, sweeps over frequency or elevation taken in different sectors have the same text in the legend. Confirmed, small.**

All four went to the Plotting session.

Scripts: `isar_density.py`, `isar_mask_window.py`, `isar_mask_spans.py`, `isar_mask_circle.py`, `isar_mask_frequency.py`, `isar_mask_cause.py`, `isar_mask_two_steps.py` (1), `isar_own_samples.py`, `isar_mask_base.py` (2), `isar_pairs.py`, `isar_pairs_sector.py`, `isar_jitter.py` (3), `plot_hold_sectors.py`, `plot_hold_base.py` (4). `isar_kit.py` makes the targets, `isar_gui.py` opens the window.
