"""Overlay for investigation 2: only raises the validity cap on the adaptive starting coarsening (stock allows 1..8).
  python build_coarse_overlay.py <copy of export root>"""
import sys
from pathlib import Path
p = Path(sys.argv[1]) / "tools/GHOST/ghost_backend/twod/adaptive_geometry.py"
s = p.read_bytes(); a = b"not 1 <= coarsening <= 8:"
assert s.count(a) == 1
p.write_bytes(s.replace(a, b"not 1 <= coarsening <= 64:"))
print("patched", p)
