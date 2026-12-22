"""Only for outstanding memory refusals, after the earlier lanes have drained."""
from pathlib import Path
from runner import one
for case in ['airfoil','duet','mantle']:
    for f in range(1,11):
        for a in (['stock','shared'] if f%2 else ['shared','stock']):
            parts=[Path('data')/g/case/str(f) for g in ('range','retry','finish')]
            if any((d/f'{a}0.cost').exists() for d in parts):continue
            errs=[d/f'{a}0.log' for d in parts if (d/f'{a}0.failed').exists()]
            assert errs and all('MemoryError' in file.read_text() for file in errs)
            one('finish',case,f,a,gb=7. if case=='airfoil' else 3.)
            assert (parts[-1]/f'{a}0.cost').is_file()
