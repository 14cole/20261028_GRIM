"""A 2-D file that covers only 5 to 175 degrees on a line that some cuts see edge-on: what is refused, and what the message says.
short_file.py CHECKOUT GROOVE.grim"""
import sys, tempfile, warnings
from pathlib import Path
import numpy as np
tree = Path(sys.argv[1]).resolve(); [sys.path.insert(0, str(tree / p)) for p in ('tools/GHOST', '')]; sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'cross_review/results/second_round/scripts')); warnings.simplefilter('ignore')
from GRIM_Backend.assembly.headless import Vehicle
from ref import write, box, facet, read
from ghost_backend.data_tools.cem_tools import grim_native as g
with tempfile.TemporaryDirectory() as folder:
    work = Path(folder); whole = dict(np.load(sys.argv[2], allow_pickle=False)); angles = [k for k in ('azimuths', 'elevations') if whole[k].size > 5][0]; full = whole[angles]
    print('the 2-D file:', angles, full.min(), 'to', full.max(), 'in', full.size, 'angles', {k: v.shape for k, v in whole.items() if getattr(v, 'ndim', 0) > 2})
    mesh = np.asarray(box(.8, 1., .2, n=2)).reshape(-1, 3, 3); hi = mesh.reshape(-1, 3).max(0); facet(str(work / 'm.facet'), mesh); (work / 'line.csv').write_text(f'x,y,z\n-.3,0,{hi[2]}\n.3,0,{hi[2]}\n')
    for lo, up in ((0., 180.), (5., 175.), (.2, 179.8)):
        keep = (full >= lo) & (full <= up); short = dict(whole); axis = 0 if angles == 'azimuths' else 1; short[angles] = full[keep]
        for k, v in whole.items():
            if getattr(v, 'ndim', 0) >= 3 and v.shape[axis] == full.size: short[k] = np.compress(keep, v, axis=axis)
        np.savez(work / 'short.npz', **short); (work / 'short.npz').rename(work / 'short.grim')
        for name, els in (('elevations 10 and 20 (never edge-on)', [10., 20.]), ('elevation -10 (always dark)', [-10.]), ('elevation 0 (edge-on)', [0.]), ('elevation 3', [3.]), ('elevations 0 and 10', [0., 10.])):
            azs = np.arange(0., 360., 30.); write(str(work / 'body.grim'), azs, np.array(els), [4.], np.full((12, len(els), 1, 4), 1e-9 + 0j))
            try:
                v = Vehicle(str(work / 'body.grim'), str(work / 'm.facet'), units='meters'); v.add_line(str(work / 'short.grim'), str(work / 'line.csv')); v.build(str(work / 'built.grim')); F = np.asarray(read(str(work / 'built.grim'))[4])[:, :, 0, 0] - 1e-9
                text = 'built, VV at azimuth 90: ' + ', '.join(f'{20 * np.log10(max(abs(x), 1e-9)) + 10.99:.1f}' for x in F[3])
            except Exception as e: text = f'refused: {type(e).__name__}: {str(e)[:330]}'
            print(f'  {tree.name} file {lo:g} to {up:g}: {name}: {text}'); [p.unlink() for p in work.glob('built*')]
