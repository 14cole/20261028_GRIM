"""Tubes whose rear end is cut at a slant, in irregular triangles against the regular mesh: slanted_rims.py CHECKOUT [GHZ] [workers=N]

The cone and tube of irregular_rims.py, 96 in long and 8 in wide, its rear end cut at 15, 30 and 45 degrees by moving the points along the tube.
Compared are the levels from 0 to 3 degrees off the nose in three planes, VV and HH together. About half a minute on two cores.
"""
from pathlib import Path

src = Path(__file__).resolve().with_name('skin_direction.py')
exec(compile(src.read_text(encoding='utf-8').split("\nif __name__ == '__main__':")[0], str(src), 'exec'))
ANGLES = np.radians([0., .1, .25, .5, 1., 1.5, 2., 3.])


def cut_tube(job):
    from GRIM_Backend.po.calculation.mesh_estimate import MeshBody, MeshShape
    sides, cut, seed, ghz = job
    mesh = rings(BODIES['cone and tube'], sides, .28 if seed else 0, seed)
    body, found = MeshBody(MeshShape(slanted(mesh, cut, -96., 4., 24.))), []
    for plane in np.radians([0., 90., 180.]):
        looks = np.stack([np.sin(ANGLES) * np.cos(plane), np.sin(ANGLES) * np.sin(plane), np.cos(ANGLES)], 1)
        found.append(20 * np.log10(np.maximum(np.abs(body.fields(looks, [ghz], workers=1)[:, 0, :2]), 1e-9)))
    return job, np.stack(found)


if __name__ == '__main__':
    ghz = next((float(part) for part in sys.argv[2:] if '=' not in part), 1.5)
    count = next((int(part[8:]) for part in sys.argv[2:] if part.startswith('workers=')), 2)
    jobs = [(sides, cut, seed, ghz) for sides in (36, 72) for cut in (15, 30, 45) for seed in (0, 1, 2)]
    with ProcessPoolExecutor(count) as pool:
        done = dict(pool.map(cut_tube, jobs))
    every = []
    for job in jobs:
        if job[2]:
            off = done[job] - done[(job[0], job[1], 0, ghz)]
            every.append(off)
            print(f'{job[0]:3d} sides, cut at {job[1]} deg, mesh {job[2]}: mean {off.mean():+5.1f}, largest {np.abs(off).max():5.1f} dB, within 1 dB {100 * (np.abs(off) < 1).mean():3.0f}%, within 3 dB {100 * (np.abs(off) < 3).mean():3.0f}%')
    off = np.stack(every)
    print(f'=== {ghz:g} GHz, irregular less regular: mean {off.mean():+.1f}, within 1 dB {100 * (np.abs(off) < 1).mean():.0f}%, within 3 dB {100 * (np.abs(off) < 3).mean():.0f}%, rms {np.sqrt((off ** 2).mean()):.1f} dB')
