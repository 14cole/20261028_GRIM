# Results of the four skeptical reviews

Four Codex sessions reviewed `main` at `3a7772b8`. The orchestrator repeated all 42 findings on the same commit, with scripts of its own. All 42 can be repeated. Some reach further than reported, some matter less, and one is no fault.

| Area | Findings | Results |
|---|---|---|
| Plotting, ISAR | 14 | [plotting.md](plotting.md) |
| PO Solver | 14 | [po_solver.md](po_solver.md) |
| Assembly | 8, and one of the orchestrator's own | [assembly.md](assembly.md) |
| GHOST | 6 | [ghost.md](ghost.md) |

The corrections are made by the sessions that own the tabs. They submit them on issue 81 like every other update.

## Did an update make something worse?

In four places a result was right before the updates and is wrong now:

- **Plotting 1:** a complex ratio turned into conic angles afterwards has VH and HV with the wrong sign.
- **Plotting 4:** in a full-circle ISAR image by backprojection the closing look counts instead of the first one.
- **Plotting 11:** levels beyond about 3e38 m² or below 1e-45 m².
- **Assembly 5:** two runs without a window can write to one parts file.

In GHOST, UPD-074 lets a few more round bodies of a very weak material through, whose weak directions are wrong with ordinary meshes. The weakness itself is older.

All other findings are gaps in functions that didn't exist before, or faults that were there before too. The one that matters most is of the second kind: files that count azimuth differently (Plotting 5).

## Ideas for speed

Nothing here is planned. None of these ideas shows a fault.

| Idea | What the reviewer measured | What it means in practice |
|---|---|---|
| PO Solver: all frequencies of a look in one step, bare metal | 4.1 times as fast on a box with 12 triangles, 2.6 times on a cylinder with 256, same bytes | Repeated: 3.1 times on the box, same bytes. A finned rocket with 2,060 triangles is over the idea's own memory limit, so nothing changes. With that limit raised it is 1.2 times as fast without bounces, and no faster with all bounces, which is the normal setting. Not worth it. |
| Assembly: check and scale the radar directions once per build instead of once per point | 23 % less time for a build with 1,000 points without shadows, same bytes | Not repeated. Small and safe, helps vehicles with many points. |
| Assembly: read an azimuth cut in blocks | 45 ms become 3 ms, same bytes | Not repeated. Nobody will notice 40 ms. |
| Plotting: Measure without loops | 78 ms become 13 ms for 36,000 samples, same results | Not repeated. Hardly noticeable. |
| ISAR: backprojection reuses its weights for the two cuts | 2.9 s become 2.6 s, last digits of one width change | Not repeated. The reviewer's times overlap. |
| ISAR: a compiled loop for backprojection | 2.5 s become 2.2 s, same bytes | Needs another compiled library in GRIM for 12 %. Not worth it. |
| GHOST: solve only half of the angles of a mirror-symmetric bare-metal section | 22 to 36 % less time with 720 and 1,440 angles, changes of 1e-13 of the peak | Not repeated. Helps only bare metal that is symmetric about y = 0, with angles that are symmetric too. |

## How to repeat a check

The scripts are in [`../scripts`](../scripts). From the top folder of a copy of this branch, with a checkout of GRIM in `CHECKOUT` and `PYTHON` set to a Python that has GRIM's requirements:

```
orchestration/reviews/UPD-024_to_028/run.sh CHECKOUT ../../cross_review/scripts/plot_findings.py 9 13
```

The numbers are those of the findings. Each run takes less than two minutes.
