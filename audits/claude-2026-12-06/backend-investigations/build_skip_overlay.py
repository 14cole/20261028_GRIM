"""Overlay for investigation 3a: after Compressed stalled on the quadratic mesh and Dense solved it, try Dense first on the
cubic mesh of the same panels when Dense is already in that mesh's admitted list. Compressed stays in the list as the retry.
Nothing else changes. The case where Dense is not in the admitted list (PR #31 repricing) is deliberately left alone.
  python build_skip_overlay.py <copy of export root>"""
import sys
from pathlib import Path
p = Path(sys.argv[1]) / "tools/GHOST/ghost_backend/twod/adaptivity.py"
s = p.read_bytes(); nl = b"\r\n" if b"\r\n" in s else b"\n"
a = b"        failures = []" + nl + b"        retry_forecast = None" + nl
assert s.count(a) == 1
add = nl.join([
    b"        if (degree == 3 and modes[0] == 'compressed' and 'dense' in modes and steps",
    b"                and steps[-1].get('polynomial_degree') == 2 and steps[-1].get('backend') == 'dense'",
    b"                and steps[-1].get('coarsening') == snapshot['_2d_hp_coarsening']",
    b"                and any(f.get('backend') == 'compressed' and 'GMRES did not converge' in f.get('reason', '')",
    b"                        for f in steps[-1].get('failed_backends') or [])):",
    b"            modes = ['dense'] + [m for m in modes if m != 'dense']",
    b"            if progress_callback is not None: progress_callback(0, 1, 'Research: Dense first on the cubic mesh after a quadratic Compressed stall')",
    b""])
p.write_bytes(s.replace(a, a + add)); print("patched", p)
