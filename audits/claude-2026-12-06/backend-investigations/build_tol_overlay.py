"""Overlay for investigations 1/5: makes three Compressed accuracy constants adjustable by environment, default stock.
  GHOST_X_OPTOL   H-matrix compression tolerance            (stock 1e-12)
  GHOST_X_OPLIM   measured operator row-error limit         (stock 1e-11)
  GHOST_X_SOLVE   backward-error limit of published solves  (stock 1e-12)
  python build_tol_overlay.py <copy of export root>"""
import sys
from pathlib import Path
root = Path(sys.argv[1]) / "tools/GHOST/ghost_backend/compressed"
E = b"float(__import__('os').environ.get('%s','%s'))"
for name, edits in (("hmatrix.py", ((b"TOLERANCE = 1e-12", b"TOLERANCE = " + E % (b"GHOST_X_OPTOL", b"1e-12")),
                                    (b"OPERATOR_ERROR_LIMIT = 1e-11", b"OPERATOR_ERROR_LIMIT = " + E % (b"GHOST_X_OPLIM", b"1e-11")))),
                    ("factor.py", ((b"SOLVE_BACKWARD_ERROR_LIMIT=1e-12", b"SOLVE_BACKWARD_ERROR_LIMIT=" + E % (b"GHOST_X_SOLVE", b"1e-12")),))):
    p = root / name; s = p.read_bytes()
    for a, b in edits:
        assert s.count(a) == 1, a
        s = s.replace(a, b)
    p.write_bytes(s); print("patched", p)
