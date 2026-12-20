"""Produce a disposable source copy from the pre-reviewed overlays, never edit input."""
from pathlib import Path
import shutil,sys
base=Path(sys.argv[1]).resolve()
out=Path(sys.argv[2]).resolve()
shutil.copytree(base/'tools'/'GHOST',out/'tools'/'GHOST',symlinks=True)
path=out/'tools/GHOST/ghost_backend/compressed/hmatrix.py'
assert not path.is_symlink()
s=path.read_text()
old='        middle = middle[_spread(total, len(middle))]'
assert s.count(old)==1
s=s.replace(old,'''        # Probe opposite midpoint parity on alternate leaves. No extra queries.
        if __import__('os').getenv('BALANCE') == '1' and _paired_densities(targets):
            middle[1::2] = np.maximum(middle[1::2]-1,tree.start[leaves[1::2]])
        elif __import__('os').getenv('BALANCE') == '2' and _paired_densities(targets) and len(middle)<=total:
            from coverage_fit import choices
            middle=choices(first,middle,leaves)[0]
'''+old)
old='            fetch = _Fetcher(oracle, order, check)\n            if m*w <= DENSE_LIST_ENTRIES'
assert s.count(old)==1
s=s.replace(old,'''            if paired_densities:
                # Tighten list fitting only. Do not change any release gate.
                targets_tolerance=[t * float(__import__('os').getenv('ALLOW','1')) for t in targets_tolerance]
'''+old)
path.write_text(s)
