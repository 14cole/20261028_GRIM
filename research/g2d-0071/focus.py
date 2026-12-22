"""Test stricter fit of non-nested transmitting interfaces with explicit projection."""
from build import change,Path,shutil
for name in ['stable','refined']:
    shutil.copytree('guard',name)
    h=Path(name)/'ghost_backend/compressed/hmatrix.py'
    change(h,'    svd_fraction = _truncation_fraction(targets)\n    paired_densities = _paired_densities(targets)', '''    rescue = plan is None and all(t._protect_rows for t in targets)
    svd_fraction = .05 if rescue else _truncation_fraction(targets)
    paired_densities = rescue or _paired_densities(targets)''')
    if name=='refined':
        change(h,'target.tolerance*scale*weight for target, scale',
               'target.tolerance*scale*weight*(.1 if rescue else 1.) for target, scale')
