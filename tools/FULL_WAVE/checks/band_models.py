"""Small material sweeps with an independent sphere series where available."""
from pathlib import Path

import numpy as np

from fullwave.materials import C0
from orchestration.checks.full_wave import bodies
from .band_poles import MEDIA,sphere
from .surface_angles import model


NAMES = ('wall','film','resin','magnetic','hard','lossless','bulk-csv','wall-csv','shell')
LIMITS = {name:(.60,.64) for name in NAMES}
TABLE = {}
TABLE['bulk-csv'] = ('Frequency_MHz,eps_real,eps_imag,mu_real,mu_imag\n'
                     '600,2.45,-.1,1.1,-.04\n620,2.57,-.08,1.07,-.04\n640,2.4,-.12,1.08,-.04\n')
TABLE['wall-csv'] = ('Frequency_GHz,Resistance_ohm,Reactance_ohm\n'
                     '.60,100,15\n.62,105,11\n.64,99,12\n')


def geometry(name,count):
    az,el = np.arange(count)*360./count,[23.]
    wall = dict(minus='pec',plus='air')
    bulk = dict(minus='d',plus='air')
    folder = Path('scratch')
    folder.mkdir(exist_ok=True)
    if name in TABLE:
        file = folder/(name+'.csv')
        file.write_text(TABLE[name],encoding='ascii')
    if name=='wall-csv':
        t,az,el,_ = model('asymmetric',count)
        return t,az,el,dict(blocks={'*':dict(wall,impedance=str(file))})
    if name=='film':
        t,_,_,_ = model('bistatic',count)
        # Two coplanar CAD facets of the rotated, translated cuboid.
        return t[[2,8]],az,el,dict(blocks={'*':dict(sheet=[72.,9.])},transmitter=(25.,42.))
    t = bodies.ball_mesh(.09 if name=='shell' else .1,3)
    if name in ('wall','hard'):
        z, = MEDIA['opaque' if name=='wall' else 'hard']
        return t,az,el,dict(blocks={'*':dict(wall,impedance=z)})
    if name=='bulk-csv':
        d = dict(table=str(file))
    else:
        e,m = MEDIA['magnetic' if name=='shell' else name]
        d = dict(eps=e,mu=m)
    if name=='shell':
        bulk = dict(wall,layers=[dict(material='d',thickness_m=.01)])
    return t,az,el,dict(blocks={'*':bulk},materials=dict(d=d))


def series(name,f):
    x = f*(2.e9*np.pi*.1/C0)
    if name in ('wall-csv','film'):
        return None
    if name=='shell':
        from .sweeps import exact
        return np.array([exact.sphere(.09,[(.1,*MEDIA['magnetic'])],g) for g in f])
    if name=='bulk-csv':
        # Independent piecewise interpolation in GHz.
        def law(g):
            a = [.60,.62,.64]
            return (np.interp(g,a,[2.45-.1j,2.57-.08j,2.4-.12j]),
                    np.interp(g,a,[1.1-.04j,1.07-.04j,1.08-.04j]))
        return .1*np.array([sphere(x[i:i+1],law(g))[0] for i,g in enumerate(f)])
    return .1*sphere(x,MEDIA['opaque' if name=='wall' else name])
