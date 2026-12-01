"""Time a complete held 8 ppw/12-layer native fixed-P3 job from clean interpreter start."""
import json
import os
from pathlib import Path
import resource
import sys
import time
import numpy as np
from trial import HERE, install, thin_gap

mode, label = sys.argv[1:]
install(mode)
counts = []
if os.environ.get('COUNT_PAIRS') == '1':
    original = thin_gap.thin_gap_moments
    def counted(obs, *args, **kwargs):
        counts.append(len(obs[0]))
        return original(obs, *args, **kwargs)
    thin_gap.thin_gap_moments = counted
survey = Path(os.environ['SURVEY']).resolve()
sys.path[:0] = [str(survey), str(survey.parents[1]/'claude-2026-11-29/discretization-study')]
import multi, bodies, methods
ch, media = bodies.held()
text = multi.geo(ch, media, fixed=(1/int(os.environ.get('PPW',8)), int(os.environ.get('DEPTH',12))), ghz=3.)
results = HERE / 'results'
(results / (label + '.geo')).write_text(text)
angles = np.arange(0., 360., 2.)
r = methods.ghost(text, 3., angles, threads=1, basis_order=3, factorization='dense')
np.savez_compressed(results/(label+'.npz'), TE=r['TE'], TM=r['TM'], angles=angles)
record = dict(mode=mode, rss_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024, metadata=r['info'], affinity=sorted(os.sched_getaffinity(0)))
if os.environ.get('COUNT_PAIRS') == '1':
    record['pairs_per_call'] = counts
(results/(label+'.json')).write_text(json.dumps(record, indent=2, default=lambda x: x.item())+'\n')
