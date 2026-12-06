"""Apply the two exact routing changes to a disposable export (baseline 414bb11)."""
from pathlib import Path
import sys

root = Path(sys.argv[1]) / "tools/GHOST/ghost_backend"
def substitute(text, old, new):
    if text.count(old) != 1:
        raise RuntimeError(f"unexpected source near {old[:100]}")
    return text.replace(old, new)

path = root / "compressed/regional_coefficients.py"
text = path.read_text()
text = substitute(text, "combined = fused_outputs(matrix, self.mesh, self.layout, rows, cols)", "combined = fused_outputs(matrix, self.mesh, self.layout, rows, cols, local_maps=(rd, cd))")
for ids, reached in (("rid", "reached_rows"), ("cid", "reached_columns")):
    old = f"{ids}=np.unique(np.concatenate({reached})) if routes else np.empty(0,int)"
    new = f"{ids}={reached}[0] if len(routes)==1 else (np.unique(np.concatenate({reached})) if routes else np.empty(0,int))"
    text = substitute(text, old, new)
path.write_text(text)

path = root / "twod/formulations/combined_regions.py"
text = path.read_text()
start = "def fused_outputs(matrix, mesh, layout, rows=None, columns=None):"
before, body = text.split(start)
body, after = body.split("def exterior_double_density", 1)
start = start[:-2] + ", *, local_maps=None):"
old = """    row_map, col_map = np.full(size, -1, int), np.full(size, -1, int)
    row_map[rows], col_map[columns] = np.arange(len(rows)), np.arange(len(columns))"""
body = substitute(body, old, "    if local_maps is None:\n" + "\n".join("    " + line for line in old.splitlines()) + "\n    else:\n        row_map, col_map = local_maps")
body = substitute(body, "if np.any(mapping >= 0):\n                routes[index].append((mapping, cc, weight))\n        if np.any(trace_map >= 0):", """active = np.flatnonzero(mapping >= 0)
            if index == 0:
                trace_rows = active
            if len(active):
                routes[index].append(((mapping, cc, weight), active, source_nodes))
        if len(trace_rows):""")
body = substitute(body, "n, np.flatnonzero(trace_map >= 0), source_nodes,", "n, trace_rows, source_nodes,")
old = """        for routes in pair:
            rr = np.unique(np.concatenate([np.flatnonzero(r >= 0) for r, c, w in routes])) if routes else []
            cc = np.unique(np.concatenate([np.flatnonzero(c >= 0) for r, c, w in routes])) if routes else []
            outputs.append(SystemScatter(matrix, n, rr, cc, routes))"""
new = """        for routed in pair:
            if len(routed) == 1:
                route, rr, cc = routed[0]
                routes = [route]
            elif routed:
                routes = [part[0] for part in routed]
                rr = np.unique(np.concatenate([part[1] for part in routed]))
                cc = np.unique(np.concatenate([part[2] for part in routed]))
            else:
                routes, rr, cc = [], [], []
            outputs.append(SystemScatter(matrix, n, rr, cc, routes))"""
body = substitute(body, old, new)
path.write_text(before + start + body + "def exterior_double_density" + after)
