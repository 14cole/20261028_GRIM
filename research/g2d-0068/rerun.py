"""Reattempt admission failures only. The solve settings and original receipts stay unchanged."""
from runner import one
from pathlib import Path
import time
from importlib.util import spec_from_file_location,module_from_spec
spec=spec_from_file_location('limits','q/range.py')
limits=module_from_spec(spec)
spec.loader.exec_module(limits)

for case in ['airfoil','duet','mantle']:
    for f in range(1,11):
        d=Path('data/range')/case/str(f)
        for arm in (['stock','shared'] if f%2 else ['shared','stock']):
            if not (d/f'{arm}0.failed').exists():continue
            if 'MemoryError' not in (d/f'{arm}0.log').read_text():continue
            until=time.monotonic()+1800
            while limits.free()<(6.62 if f>=9 else 5.5):
                if time.monotonic()>until:raise MemoryError('wait for a quieter lane and resume')
                time.sleep(4)
            one('retry',case,f,arm,gb=7. if case=='airfoil' else 3.)
