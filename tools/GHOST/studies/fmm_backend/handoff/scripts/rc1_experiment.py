"""Two experiments on RC1's cost for large bodies. Neither is a proposed patch.

    python rc1_experiment.py RC1_CHECKOUT/tools/GHOST/studies/fmm_backend kite 16 --pieces 64 --floor 3e-13
    python rc1_experiment.py RC1_CHECKOUT/tools/GHOST/studies/fmm_backend airfoil 8 --floor 3e-13 --seeds 60

``--pieces N`` computes the wave moments of a cluster N unknowns at a time, which
bounds their temporary arrays, and returns freed memory to the system once the
bases are built. ``--floor F`` drops singular values below F times each far
list's largest. 361 angles, 4 threads, batches of 64, as in the study.
``--seeds N`` repeats GHOST's random acceptance check N times instead of solving.
"""
import argparse
from pathlib import Path
import sys
from unittest.mock import patch

p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
p.add_argument('study'); p.add_argument('geometry'); p.add_argument('frequency', type=float)
p.add_argument('--pieces', type=int); p.add_argument('--floor', type=float); p.add_argument('--seeds', type=int)
o = p.parse_args()
sys.path.insert(0, str(Path(o.study).resolve()))
import numpy as np
import pipeline
from ghost_backend.compressed import nested
from ghost_backend.execution.memory import release_free_heap

linalg, moments, expand = nested.la, nested.Waves.moments, nested.Basis.accept


class Floor:
    def __getattr__(self, name):
        return getattr(linalg, name)

    def svd(self, core, **options):
        u, s, vh = linalg.svd(core, **options)
        return u, np.where(s > o.floor*s[0], s, 0.) if o.floor and len(s) else s, vh


def in_pieces(self, f, dofs, *rest):
    if not o.pieces or len(dofs) <= o.pieces:
        return moments(self, f, dofs, *rest)
    return np.concatenate([moments(self, f, dofs[i:i+o.pieces], *rest) for i in range(0, len(dofs), o.pieces)])


accepted = [0]


def accept(self, c, result):
    expand(self, c, result)
    accepted[0] += 1
    if o.pieces and accepted[0] % 32 == 0:
        release_free_heap()


with patch.object(nested, 'la', Floor()), patch.object(nested.Waves, 'moments', in_pieces), patch.object(nested.Basis, 'accept', accept):
    if o.seeds:
        import acceptance
        found = acceptance.check(o.geometry, o.frequency, o.seeds)
        print('RC1, {} {:g} GHz, pieces {}, floor {}: largest sampled row error VV {:.1e}, HH {:.1e}, limit 1e-11; rejected VV {:.0f}, HH {:.0f} of {}'.format(
            o.geometry, o.frequency, o.pieces, o.floor, *found[:, :, 0].max(0), *found[:, :, 1].sum(0), len(found)))
        raise SystemExit
    report, fields = pipeline.run(o.geometry, o.frequency, 'compressed', 361, batch=64)
reference = np.load(Path(__file__).resolve().parents[1]/'evidence/fields/{}-{:g}-361.npz'.format(o.geometry, o.frequency))['fields']
error = abs(np.asarray(fields)-reference).max(0)/abs(reference).max(0)
print('RC1, {} {:g} GHz, pieces {}, floor {}: {} unknowns, {:.1f} s, +{:.0f} MiB, operators {} MiB, gate {}, field differences {}'.format(
    o.geometry, o.frequency, o.pieces, o.floor, report['unknowns'], report['seconds'], report['added_mib'],
    [round(v) for v in report['operator_mib']], report['gate'], ['%.1e' % e for e in error]))
