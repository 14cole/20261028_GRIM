"""A wedge nose with a coating and bare metal behind it: does the estimate read too low near the nose, as the window says?

    coated_nose.py CHECKOUT

Long prisms with a pointed nose, bare, with the nose coated, and coated all over, against GHOST's 2-D solution: dB of the average level within
4 degrees of the nose, from 5 to 10, and from 11 to 30. VV and HH as for a wing seen from the front. 20 seconds.
"""
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

for name in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ.setdefault(name, '1')
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / 'UPD-053')]
import numpy as np
import prisms

prisms.LOOKS = np.arange(0., 31., 1.)
import part_coated
from part_coated import exact

part_coated.LOOKS = prisms.LOOKS
from prisms import F, WAVE, prism

BODIES = {'nose of 34 degrees, 10 long': [(5, 0), (1.7, 1), (-5, 1), (-5, -1), (1.7, -1)],
          'nose of 34 degrees, 5 long': [(2.5, 0), (-.8, 1), (-2.5, 1), (-2.5, -1), (-.8, -1)],
          'nose of 60 degrees, 10 long': [(5, 0), (3.27, 1), (-5, 1), (-5, -1), (3.27, -1)]}
SKINS = {'bare': (0, 0, 0, 0, 0), 'nose coated': (1, 0, 0, 0, 1), 'all coated': (1, 1, 1, 1, 1)}


def one(job):
    from ghost_backend.assembly.mesh_estimate import MeshBody, MeshShape
    body, skin, ohm = job
    corners, coated, turn = BODIES[body], np.array(SKINS[skin], bool), np.radians(prisms.LOOKS)
    looks, fields = np.stack([np.cos(turn), np.sin(turn), 0 * turn], 1), []
    for length in (12, 6):
        whole = prism(corners, length)
        more = dict(coated_area=whole[:10][np.repeat(coated, 2)]) if skin == 'nose coated' else {}
        options = dict(impedance=np.array([ohm / 376.730313668])) if coated.any() else {}
        fields.append(MeshBody(MeshShape(whole, **more)).fields(looks, [F], workers=1, **options)[:, 0])
    guess = ((fields[0] - fields[1]) / (6 * WAVE))[:, [1, 0]].T
    level = lambda field: 10 * np.log10(np.mean(np.abs(field) ** 2, axis=-1))
    truth = exact(corners, coated, ohm)
    return body, skin, ohm, [[level(guess[pol][a:b]) - level(truth[pol][a:b]) for a, b in ((0, 5), (5, 11), (11, 31))] for pol in (0, 1)]


if __name__ == '__main__':
    jobs = [(body, skin, ohm) for body in BODIES for skin in SKINS for ohm in ((120 + 150j, 300 + 80j, 60 - 200j, 377 + 0j) if skin != 'bare' else (0j,))]
    print('dB of the average, estimate less exact, 0-4 / 5-10 / 11-30 degrees from the nose')
    with ProcessPoolExecutor(3) as pool:
        for body, skin, ohm, off in pool.map(one, jobs):
            print(f"{body:28s} {skin:12s} {'' if skin == 'bare' else format(ohm, '.0f'):9s} " + '   '.join(
                f"{pol} " + ' / '.join(f'{x:+5.1f}' for x in row) for pol, row in zip(('VV', 'HH'), off)), flush=True)
