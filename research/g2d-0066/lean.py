"""Build a throwaway, full-width lifetime variant. Reject changes in source."""
from pathlib import Path
import shutil
target=Path('lean')
shutil.copytree('parent',target)
p=target/'ghost_backend/linalg/sweep.py'
s=p.read_text()
import hashlib
assert hashlib.sha256(p.read_bytes()).hexdigest()=='6fe4ff7c41edbd6b75ed54f8145ba37c3b0cc06befeb4d0a9dde391a0b813ee3'
def change(a,b):
    global s
    assert s.count(a)==1
    s=s.replace(a,b)
change("            difference = value - candidate @ recovery","""            difference = candidate @ recovery
            np.subtract(value, difference, out=difference)""")
change("""    recovery = state.q.conj().T @ scaled
    remainder = scaled - state.q @ recovery

    correction = state.q.conj().T @ remainder
    recovery += correction
    remainder -= state.q @ correction""","""    # The normalized batch is private and no longer needed after projection.
    remainder, scaled = scaled, None
    if existing:
        recovery = state.q.conj().T @ remainder
        remainder -= state.q @ recovery
        correction = state.q.conj().T @ remainder
        recovery += correction
        remainder -= state.q @ correction
    else:
        recovery = np.empty((0, count), dtype=complex)
        correction = None""")
change("                remainder = scaled.copy()","                remainder, scaled = scaled, None")
change("    result = state.x @ recovery + new_solution @ extension","""    if not existing:
        result = new_solution @ extension
    else:
        result = state.x @ recovery
        if rank:
            result += new_solution @ extension""")
p.write_text(s)
