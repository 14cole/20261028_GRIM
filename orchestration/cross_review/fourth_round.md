# Fourth skeptical review: the corrections of 2026-12-29, UPD-205 to 213

The [third round](third_round.md) led to these updates. Apart from their authors and the orchestrator nobody has looked at them.

- **PO Solver:** UPD-212, the edge rule for small roundings. Before: `main` 2291f6ef. After: the same with UPD-212 (d2af2cfd).
- **ISAR, Plotting, PPT:** UPD-205, 206, 208, 210, 213. Before: `main` 1fbbfe8a. After: `main` 2291f6ef with UPD-213 (4ac55618).

The rules, the order of importance and the known limits of the earlier rounds hold. Known besides, not a fault:

- PO Solver: field across a thin fin (VV) is not better with the rule; coated thin edges read 4 to 5 dB too low (100 ohm), an absorber 11 to 18 dB; rear rim fillets of 0.13 to 0.4 wavelengths are several dB off; a crease of 10 to 30 degrees at the other end of a flat side is no edge in coarse roundings; very rough meshes hide a small fillet; memory with many frequencies; hidden rims where solids touch; looks into round pipes; a nose that is a separate solid; shadows of large meshes.
- ISAR: one direction missing in every pass of a sweep with several passes splits the image in two.
