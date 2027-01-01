"""Candidate sensitivity rules. Never read the reference to form a mask."""
import numpy as np

from fullwave.refinement import compare_samples,angular_change,MAIN,WEAK
from .angular_max import nearby


def rules(fine,coarse,az,el,kR,mesh,*,monostatic=True):
    """All candidates retain the existing pointwise magnitude and complex tests."""
    s = compare_samples(fine,coarse)
    change = abs(s.delta)
    active = s.stronger>=s.peak*1.e-4
    db = abs(s.db)>np.where(s.main,1.,3.)
    base = active & (db | (s.relative>np.where(s.main,MAIN,WEAK)))
    yield 'point',base
    r = mesh['edge_ratio']
    angular = nearby(change,az,el,kR,monostatic)
    point,extra,local = angular_change(s,fine,(az,el),kR,monostatic)
    np.testing.assert_array_equal(point,base)
    np.testing.assert_array_equal(angular,local)
    np.testing.assert_array_equal(base | (active & (angular>WEAK*abs(fine))),point | extra)
    def forecast(p):
        # An unchanged or inverted scale is already a global alert.
        return r**p/(1.-r**p) if 0.<r<1.-1.e-12 else 0.
    linear,quadratic = forecast(1),forecast(2)
    for name,error in [('quadratic',quadratic*change),('linear',linear*change),
                       ('angular',angular),('joint',np.maximum(linear*change,angular)),
                       ('product',max(1.,linear)*angular)]:
        yield name,base | (active & (error>WEAK*abs(fine)))


def score(error,mask,alerts):
    """Retain false alarms on good samples as well as completely missed outliers."""
    d = abs(error)
    good = mask & (d<=1.)
    bad = mask & (d>3.)
    quiet = mask & ~alerts
    return dict(count=int(mask.sum()),within=int(good.sum()),off=int(bad.sum()),
                flags=int((mask & alerts).sum()),good_flags=int((good & alerts).sum()),
                missed_one=int((quiet & ~good).sum()),missed=int((bad & quiet).sum()),
                worst=float(d[mask].max(initial=0.)),quiet=float(d[quiet].max(initial=0.)))


def aggregate(rows):
    rows = list(rows)
    return {key:(max if key in ('worst','quiet') else sum)(r[key] for r in rows)
            for key in rows[0]}


HEAD = ('| Rule | Band | Samples | Within 1 dB | >3 dB | Flags | Flags ≤1 dB | '
        'Quiet >1 dB | Quiet >3 dB | Worst quiet dB | Worst dB |')
LINE = '|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|'


def table(data):
    lines = [HEAD,LINE]
    for band in ('main','weak'):
        for name in dict.fromkeys(r['rule'] for r in data):
            v = aggregate(r[band] for r in data if r['rule']==name)
            lines.append(f"| {name} | {band} | {v['count']} | {v['within']} | {v['off']} | "
                         f"{v['flags']} | {v['good_flags']} | {v['missed_one']} | {v['missed']} | "
                         f"{v['quiet']:.4f} | {v['worst']:.4f} |")
    return lines
