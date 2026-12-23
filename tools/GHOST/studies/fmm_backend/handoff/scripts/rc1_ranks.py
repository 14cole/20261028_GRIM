"""Why RC1 stores so much for VV (TE) on a large smooth conductor: ranks of its far lists.

    python rc1_ranks.py RC1_CHECKOUT/tools/GHOST/studies/fmm_backend kite 16

The first argument is the study folder copied into an RC1 checkout (compare_rc1.sh
does that). It builds both operators as a normal solve does, reads the singular
values that nested.fill computes, and stops before the inverse. The solver's
arithmetic is unchanged.
"""
import argparse
from pathlib import Path
import sys
import threading
from unittest.mock import patch

p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
p.add_argument('study'); p.add_argument('geometry'); p.add_argument('frequency', type=float)
o = p.parse_args()
sys.path.insert(0, str(Path(o.study).resolve()))
import numpy as np
import pipeline
from ghost_backend.compressed import nested

linalg, original, local, seen = nested.la, nested.fill, threading.local(), {'TE': [], 'TM': []}


class Spy:
    def __getattr__(self, name):
        return getattr(linalg, name)

    def svd(self, core, **options):
        u, s, vh = linalg.svd(core, **options)
        # Each worker handles one list at a time: first TE, then TM.
        local.turn = not getattr(local, 'turn', False)
        seen['TE' if local.turn else 'TM'].append((core.shape, s))
        return u, s, vh


class Done(BaseException):
    pass


def fill(plan, oracle, targets, *rest):
    original(plan, oracle, targets, *rest)
    for name, target in zip(('TE', 'TM'), targets):
        kept = np.array([len(row.v) for row in target.far])
        size = np.array([row.nbytes for row in target.far])/2**20
        print('{}: {} far lists, {:.0f} MiB, rank mean {:.0f}, largest {}'.format(name, len(kept), size.sum(), kept.mean(), kept.max()))
        largest = sorted(zip(size, kept), reverse=True)[:8]
        print('   largest lists (MiB, rank):', ', '.join('{:.0f}, {}'.format(*v) for v in largest))
        for shape, s in sorted(seen[name], key=lambda v: -min(v[0]))[:4]:
            print('   block {} x {}: singular values above 1e-12, 1e-13, 1e-14, 1e-15 of the largest:'.format(*shape),
                  ', '.join(str(int((s > e*s[0]).sum())) for e in (1e-12, 1e-13, 1e-14, 1e-15)))
    raise Done


with patch.object(nested, 'la', Spy()), patch.object(nested, 'fill', fill):
    try:
        pipeline.run(o.geometry, o.frequency, 'compressed', 1)
    except Done:
        pass
