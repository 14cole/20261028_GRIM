"""Open two-turn Archimedean spiral thin film, one explicit primitive per panel.  python spiral.py <panels> <eps_re> <eps_im> <mu_re> <mu_im> <out.geo>"""
import sys
import numpy as np
n = int(sys.argv[1]); er, ei, mr, mi = sys.argv[2:6]; out = sys.argv[6]
t = np.linspace(0.0, 4 * np.pi, 200001); r = 0.05 + 0.02 * t / (2 * np.pi); x, y = r * np.cos(t), r * np.sin(t)
s = np.concatenate([[0.0], np.cumsum(np.hypot(np.diff(x), np.diff(y)))]); u = np.linspace(0.0, s[-1], n + 1); px, py = np.interp(u, s, x), np.interp(u, s, y)
lines = ["Title: two-turn spiral thin film", "Segment: layer 1", "properties: 1 1 10 0 0"]
lines += [f"{px[i]!r} {py[i]!r} {px[i + 1]!r} {py[i + 1]!r}".replace("np.float64(", "").replace(")", "") for i in range(n)]
lines += ["IBCS_Resistances:", "10 thin_dielectric 0.0002 2", "", "Dielectrics:", f"2 {er} {ei} {mr} {mi}"]
open(out, "w").write("\n".join(lines) + "\n"); print(out, "panels", n, "length", round(float(s[-1]), 4))
