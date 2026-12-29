"""Vehicles built by two versions, compared look by look: where do the results differ, and by how much?

same_builds.py build CHECKOUT FOLDER ROCKET139     builds into FOLDER (the example of Assembly, and the files of UPD-139: joint, latches, inlet)
same_builds.py compare FOLDER_OLD FOLDER_NEW
"""
import sys
from pathlib import Path
import numpy as np
if sys.argv[1] == 'build':
    tree, out, rocket = (Path(v).resolve() for v in sys.argv[2:5]); sys.path.insert(0, str(tree)); sys.path.insert(1, str(tree / 'tools/GHOST')); out.mkdir(parents=True, exist_ok=True)
    from GRIM_Backend.assembly.headless import Vehicle
    example = tree / 'GRIM_Backend/assembly/example'
    def build(name, body, mesh, parts=(), lines=(), **more):
        vehicle = Vehicle(body, mesh, units='inches')
        for response, points, *place in parts: vehicle.add_3d_part(response, points, **(place[0] if place else {}))
        for response, points in lines: vehicle.add_line(response, points, **more)
        try: built = vehicle.build(out / f'{name}.grim'); print('built', name, Path(built.output_path).name, flush=True)
        except Exception as exc: print('REFUSED', name, type(exc).__name__, str(exc)[:300], flush=True)
    build('example, slanted seams', example / 'rocket.grim', example / 'rocket.stl', [(example / 'fastener.grim', example / 'fastener.csv')], [(example / 'seam.grim', example / 'seam.csv')], correct_slant=True)
    build('example, seams as they are', example / 'rocket.grim', example / 'rocket.stl', [], [(example / 'seam.grim', example / 'seam.csv')])
    build('rocket of UPD-139, joint', rocket / 'rocket.grim', rocket / 'rocket.stl', [], [(rocket / 'joint.grim', rocket / 'joint.csv')])
    build('rocket of UPD-139, latches', rocket / 'rocket.grim', rocket / 'rocket.stl', [(rocket / 'latch.grim', rocket / 'latches.csv')])
else:
    old, new = map(Path, sys.argv[2:4]); wrong = 0
    for path in sorted(old.glob('*.grim')):
        if not (new / path.name).exists(): print('missing in the new version:', path.name); continue
        with np.load(path, allow_pickle=False) as a, np.load(new / path.name, allow_pickle=False) as b:
            key = 'rcs_complex' if 'rcs_complex' in a.files else 'rcs'; x, y = a[key], b[key]; el, az = a['elevations'], a['azimuths']
            if x.shape != y.shape: print(path.name, 'shapes', x.shape, y.shape); continue
            print(f'{path.stem}: {x.shape[0]} azimuths, elevations {el.min():g} to {el.max():g}, {x.shape[2]} frequencies')
            for i, e in enumerate(el):
                same = np.array_equal(x[:, i], y[:, i], equal_nan=True)
                if same: continue
                db = 20 * np.log10(np.maximum(np.abs(y[:, i]), 1e-9) / np.maximum(np.abs(x[:, i]), 1e-9)); lost = np.isfinite(x[:, i]) != np.isfinite(y[:, i])
                looks = np.unique(np.argwhere(~np.isclose(x[:, i], y[:, i], rtol=1e-12, atol=0, equal_nan=True))[:, 0]); worst = np.unravel_index(np.nanargmax(np.abs(db)), db.shape)
                print(f'   elevation {e:g}: {len(looks)} azimuths differ ({az[looks].min() if len(looks) else 0:g} to {az[looks].max() if len(looks) else 0:g}); median change {np.nanmedian(np.abs(db[looks])) if len(looks) else 0:.2f} dB, 90% below {np.nanpercentile(np.abs(db[looks]), 90) if len(looks) else 0:.2f}, largest {db[worst]:+.1f} dB at azimuth {az[worst[0]]:g} ({20 * np.log10(abs(x[:, i][worst])):.1f} dBsm before); {int(lost.sum())} values newly missing or there')
            print('   everything else is the same to the last bit')
