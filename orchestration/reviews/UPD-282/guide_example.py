"""check.py CHECKOUT: the guide's example and sentences on the support-referenced difference, and opposite range-phase signs."""
import os, re, sys, pathlib, warnings
import numpy as np
T = pathlib.Path(sys.argv[1]); sys.path.insert(0, str(T)); os.chdir(pathlib.Path(__file__).parent)
from GRIM_Backend.datasets.grid import RcsGrid
rng = np.random.default_rng(1); az, el, f, pol = np.arange(0., 10), np.array([0.]), np.array([9., 10.]), np.array(["VV", "HH"])
def grid(seed, **extra):
    r = np.random.default_rng(seed); s = (len(az), 1, 2, 2); field = r.normal(size=s) + 1j * r.normal(size=s)
    return RcsGrid(az, el, f, pol, field, extra=extra) if "extra" in RcsGrid.__init__.__code__.co_varnames else RcsGrid(az, el, f, pol, field)
a, b = grid(1), grid(2); a.save("target_on_support.grim"); b.save("support_only.grim")
text = (T / "GRIM_Backend/docs/README.md").read_text().replace("\r\n", "\n"); part = text.split("## Support-referenced difference in scripts")[1]
code = re.search(r"```python\n(.*?)```", part, re.S)[1]; print(code)
exec(compile(code, "guide", "exec"), {})
d = RcsGrid.load("difference.grim"); print("difference right:", np.abs(d.rcs - (a.rcs - b.rcs)).max() < 1e-5 * np.abs(a.rcs).max())
c = a.coherent_subtract(b); print("same as coherent_subtract:", np.array_equal(np.asarray(c.rcs), np.asarray(d.rcs)) or float(np.abs(c.rcs - d.rcs).max()))
print("what the result stores:", sorted(d.extra)[:20]); print(str(d.extra.get("support_reference_difference_json"))[:900])
minus = RcsGrid(az, el, f, pol, a.rcs, extra={"range_phase_convention": "S~exp(-j*2*k*R)"}) if "extra" in RcsGrid.__init__.__code__.co_varnames else None
print("constructor takes extra:", minus is not None)
