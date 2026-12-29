# PO SOLVER CROSS REVIEW 2 (Codex): R8

**Verdict.** The unit and cut-selection fixes passed for supported inputs, but a manually altered unit produced a warning and let PO Solver queue the previous unit without a fresh choice.

## P1 · Mesh units

At `c7edff98ee165cc1e925faa015015b7656e497e1`, all ten spellings produced the expected full name in the saved result, the PO Solver form after **Use these settings**, the validated settings and the Assembly unit selector.

| Submitted to the writer | Observed in all four places |
| --- | --- |
| `in`, `inch`, `inches` | inches |
| `mm`, `millimeters` | millimeters |
| `m`, `meters`, ` M ` | meters |
| `ft`, `feet` | feet |

**Malformed metadata control.** The current writer correctly rejected `yards`. To isolate reader behavior I changed only the stored unit in a temporary copy from `feet` to `yards`. PO Solver asked for a choice, yet kept `feet` selected. Assembly had no unit selected. Back in PO Solver, clicking **Solve** with a fresh output name passed `feet` to the worker launch point. The test intercepted that call and canceled the queue. This requires a file the current writer would reject. The [unit selector](../../../../GRIM_Backend/po/workspace.py#L459-L461) leaves a prior selection in place on a failed lookup and the [settings check](../../../../GRIM_Backend/po/workspace.py#L967-L977) reads it. A possible safeguard is to require an explicit choice after the lookup fails.

## P6 · Selection and display

Two synthetic files, A and B, shared one entry on each axis. The test varied the selected row, the axis on the horizontal scale, the cut and the displayed channels. Each sweep used three cuts with A alone, both and B alone. All 54 states agreed with the expected visible files and button state. In 18 states the marked result had no data on the selected cut. Clicking the disabled Assembly button emitted zero transfers. A final enabled click sent B, and Assembly selected B.

## Repeat

`python orchestration/reviews/po_round2_codex/R8/window_units.py`

[Script](window_units.py) · [Recorded observations](observed.json)

Codex used fresh Qt settings on Linux with PySide6 6.11.1 offscreen and a 12-triangle cube. A test double supplied constant arrays to the existing writer. The window and result reader ran directly. This is a file and control regression test only. There is no physical reference or 3 dB measurement. It does not cover joints, shallow steps, the bounce patch or solver calculations. All fixtures were temporary. No GRIM application code changed.
