"""Overlay for investigation 3b: makes the GMRES progress rule and iteration cap adjustable by environment, default stock.
  GHOST_X_PROGRESS  a restart cycle must bring the worst error below previous*this (stock 0.5)
  GHOST_X_CAP       total iteration cap per batch (stock 120)
  python build_gmres_overlay.py <copy of export root>"""
import sys
from pathlib import Path
p = Path(sys.argv[1]) / "tools/GHOST/ghost_backend/compressed/factor.py"
s = p.read_bytes()
for a, b in ((b"worst>previous/2:", b"worst>previous*float(__import__('os').environ.get('GHOST_X_PROGRESS','0.5')):"),
             (b"iteration_cap=GMRES_ITERATION_CAP", b"iteration_cap=int(__import__('os').environ.get('GHOST_X_CAP',GMRES_ITERATION_CAP))")):
    assert s.count(a) == 1, a
    s = s.replace(a, b)
p.write_bytes(s); print("patched", p)
