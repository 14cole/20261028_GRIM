# Fifth skeptical review: the PO Solver's last two updates, UPD-212 and 216

Apart from their author and the orchestrator nobody has looked at the corrected versions. Before: `main` 77ac60b6. After: the same with every commit of UPD-212 and 216 on the board. The edge rule comes first. The bodies of several solids follow once their next correction is on the board.

- **UPD-212, the edge rule.** A rounding much smaller than the wavelength is an edge, however finely it is meshed. Corrected since the [fourth round](results/fourth_round/po_solver.md): a step, rib or gap much lower than the wavelength is no edge, creases at the ends of a rounding count once, and many frequencies need little memory. Code: `GRIM_Backend/po/calculation/small_roundings.py`, `mesh_estimate.py`.
- **UPD-216, "Solve the round body with GHOST"** for a body that is drawn as several solids: nose, tube, sleeves, nozzle, fins, layers, touching or overlapping, with shared corners or without. Code: `GRIM_Backend/po/calculation/round_body.py`. Findings on its earlier versions: [UPD-216](../reviews/UPD-216/README.md).

**What counts most:** numbers that come out more than 3 dB wrong where `main` has them right, or where GRIM says nothing. Then a run that stops, a round body that isn't found although it is there, or one that is found where there is none. Then time and memory. Exact answers for round bodies come from GHOST's round-body solver, for long straight edges from its 2-D solver.

**Think of bodies that the author didn't try:** other proportions, other meshes (uneven, split, long strips, few sides), other frequencies, blocks in another order, a body that is moved or turned, coated blocks, open ends, inlets.

The rules and the order of importance of the earlier rounds hold: repeat every finding with a script of its own, compare with `main`, and say how far off in dB, at which looks. Known, not a fault:

- Field across a thin fin (VV) is no better with the rule. Close to the plane of a thin plate whose far side is rounded too, VV reads up to 13 dB higher than in `main`. Exactly in that plane the far side counts half, so VV drops by up to 8 dB there, and between two meshes of the same body single looks near it differ by up to 19 dB ([numbers](../reviews/UPD-212/README.md)). Coated thin edges read 2 to 5 dB too low (100 ohm and 50+100j ohm), an absorber 11 to 18 dB.
- Steps of 0.1 to 0.3 wavelengths, a step down, and several low steps on one body: PO stays 5 to 9 dB off on average within 10 degrees of the nose, before and after. Rear rim fillets of 0.13 to 0.4 wavelengths are several dB off.
- VV of a rounded block moves with refining (4% of the looks within 20 dB of the peak by more than 3 dB at 3 GHz) and by up to 1 dB when the body is moved.
- PO alone counts the joint of two solids as an edge. With an axis that lies 0.15 to 0.3% of the length beside the origin no round body is found. Pipes with a flare, a step or a round bottom are up to 8 dB off.
- The owner has no strap-on boosters: leave them out.
