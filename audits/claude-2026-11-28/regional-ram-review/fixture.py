"""Rod farm: 24 bodies, 32 dielectric regions plus air.

  8 shell-and-core rods (TYPE 3 outside, TYPE 5 inside); in four of them shell and core are
    different material entries with identical values, so the interface joins equal wavenumbers
  8 coated conductors (TYPE 3 outside, TYPE 4 inside) whose core is half PEC, half impedance
  8 plain rods
Materials 1 and 2 are identical, as are 3 and 4; 5 is magnetic.
"""
import os
import numpy as np

GHZ = 6.0
SIDES = 16


def ring(radius, center, start=0, stop=SIDES):
    t = -2 * np.pi * np.arange(SIDES + 1) / SIDES            # clockwise
    p = np.column_stack((center[0] + radius * np.cos(t), center[1] + radius * np.sin(t)))
    return [" ".join(f"{v:.17g}" for v in (*a, *b)) for a, b in zip(p[start:stop], p[start + 1:stop + 1])]


def text(n=3):
    lines = ["Title: rod farm"]
    pairs = [(1, 2), (1, 3), (3, 4), (5, 1), (2, 1), (4, 3), (3, 5), (2, 4)]
    coats = [1, 3, 5, 2, 4, 1, 3, 5]
    plain = [2, 4, 5, 1, 3, 2, 4, 5]
    body = 0
    rows, cols = (int(v) for v in os.environ.get("FARM", "4,6").split(","))     # FARM=8,8 gives 64 bodies
    for row in range(rows):
        for col in range(cols):
            c = (0.055 * col + 0.004 * row, 0.055 * row - 0.003 * col)
            kind = (row + col) % 3
            index = body // 3
            if kind == 0:
                shell, core = pairs[index % 8]
                lines += [f"Segment: shell_{body} 3", f"properties: 3 {n} 0 {shell} 0"] + ring(0.018, c)
                lines += [f"Segment: core_{body} 5", f"properties: 5 {n} 0 {shell} {core}"] + ring(0.010, c)
            elif kind == 1:
                m = coats[index % 8]
                lines += [f"Segment: coat_{body} 3", f"properties: 3 {n} 0 {m} 0"] + ring(0.018, c)
                lines += [f"Segment: pec_half_{body} 4", f"properties: 4 {n} 0 {m} 0"] + ring(0.011, c, 0, SIDES // 2)
                lines += [f"Segment: ibc_half_{body} 4", f"properties: 4 {n} 10 {m} 0"] + ring(0.011, c, SIDES // 2, SIDES)
            else:
                lines += [f"Segment: rod_{body} 3", f"properties: 3 {n} 0 {plain[index % 8]} 0"] + ring(0.016, c)
            body += 1
    values = {1: "2.6 -0.03 1 0", 2: "2.6 -0.03 1 0", 3: "4.0 -0.1 1 0", 4: "4.0 -0.1 1 0", 5: "2.2 -0.01 1.3 -0.05"}
    if os.environ.get("UNIQUE_MEDIA"):
        # Every region gets its own material entry (so the solver sees one region per shell, core, coat and rod);
        # the values still cycle through the same five, so many regions share a wavenumber.
        out, table, next_id = [], {}, [100]
        def fresh(old):
            next_id[0] += 1; table[next_id[0]] = values[int(old)]; return str(next_id[0])
        shell_of = {}
        for line in lines:
            if line.startswith("properties:"):
                f = line.split()
                if f[1] == "3":
                    f[4] = fresh(f[4]); current_outer = f[4]
                elif f[1] == "5":
                    f[4], f[5] = current_outer, fresh(f[5])
                elif f[1] == "4":
                    f[4] = current_outer
                line = " ".join(f)
            out.append(line)
        lines, values = out, table
    lines += ["IBCS_Resistances:", "10 constant 120 40 0 0", "", "Dielectrics:"] + [f"{i} {v}" for i, v in sorted(values.items())]
    return "\n".join(lines) + "\n"
