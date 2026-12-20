"""Build a scratch copy. Supply the path to disposable tools/GHOST."""
from pathlib import Path
import sys
p=Path(sys.argv[1])/'ghost_backend/compressed/hmatrix.py'
src=p.read_bytes()
nl=b'\r\n' if b'\r\n' in src else b'\n'
def extend(line,add):
    global src
    needle=line.encode()+nl
    assert src.count(needle)==1
    src=src.replace(needle,needle+add.encode().replace(b'\n',nl)+nl)
extend('    paired_densities = _paired_densities(targets)','    import selective\n    special = selective.identify(targets[0])')
extend('            targets_tolerance = [target.tolerance*scale*weight for target, scale in zip(targets, scales)]',
       '            factor = selective.factor(special, a, b, columns)\n            if factor != 1.:\n                targets_tolerance = [factor*t for t in targets_tolerance]')
extend('            rows, rank, queries = result','            selective.record(special,k,rows,rank,queries)')
p.write_bytes(src)
text=p.read_bytes().decode().replace('\r\n','\n')
start=text.index('        def fit(k, check, guess, projection=None):')
end=text.index('        # A spread pilot',start)
part=text[start:end].replace('svd_fraction*tol','local_tail*tol').replace('svd_fraction=svd_fraction/fit_fraction','svd_fraction=local_tail/fit_fraction')
part=part.replace('factor = selective.factor(special, a, b, columns)','factor, tail = selective.scale(special, a, b, columns)\n            local_tail = svd_fraction*(tail/factor)')
p.write_bytes((text[:start]+part+text[end:]).encode().replace(b'\n',nl))
