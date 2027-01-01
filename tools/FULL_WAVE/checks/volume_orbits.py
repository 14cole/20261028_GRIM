"""Look orbits on the grid actually used to discretize polarizable bodies."""
from argparse import ArgumentParser
from time import perf_counter,process_time

import numpy as np

from fullwave import solve
from fullwave.files import frame
from fullwave.materials import C0
from orchestration.checks.full_wave.bodies import ball_mesh,box
from .metrics import report,score

CASES = ('cube','turned','graded','skew','sphere','poles')
MODE = {'direct':(False,False),'sample':(False,True),
        'fold':(True,False),'both':(True,True)}
ORIGIN = np.array([1.3,-.75,.53])


def job(name,count=144,cells=8,ka=1.48):
    origin = ORIGIN
    ghz = ka*C0/(2.e8*np.pi)
    az = np.arange(count)*360./count
    el = [14.]
    size = np.full(3,.1)
    medium = dict(eps=2.5-.1j)
    if name in ('turned','graded','skew'):
        size = np.array([.1,.075,.0625])
        if name=='graded':
            az = [44.]
            el = np.linspace(-90.,90.,count)
            medium = dict(eps=dict(diagonal=[2.35,2.03,1.92]),
                          mu=dict(axis='x',at_m=[1.20,1.40],values=[1.04,1.25]))
        else:
            el = [-14.,14.]
            medium = dict(eps=dict(tensor=[[1.8,.15,.09],[.15,1.46,-.07],[.09,-.07,2.13]]))
            if name=='skew':
                medium['mu'] = dict(axis='x',at_m=[1.20,1.40],values=[1.03,1.12])
                el = [19.]
    elif name=='cube':
        medium['mu'] = 1.11-.01j
    elif name=='poles':
        az = [0.,90.,180.,270.]
        el = np.linspace(-90.,90.,count+1)
    mesh = ball_mesh(.1,3) if name=='sphere' else box(-size,size)
    return dict(mesh=mesh+origin,frequencies=[ghz],azimuths=az,elevations=el,
                materials={'a':medium},blocks={'*':dict(minus='a',plus='air')},
                progress=None,options=dict(threads=1,volume_cells=cells))


def run(mode,name,count,cells,ka):
    problem = job(name,count,cells,ka)
    symmetry,sample = MODE[mode]
    opts = problem['options']
    opts.update(symmetry=symmetry,angular_interpolation=sample)
    start = perf_counter()
    t = process_time()
    answer = solve(**problem)
    cpu_s = process_time()-t
    d = answer.diagnostics[0]
    field = answer.field.reshape(-1,4)
    item = dict(name=name,mode=mode,ghz=problem['frequencies'][0],count=count,ka=ka,
                cells=cells,actual=len(field),options=opts,cpu_s=cpu_s,detail=d,
                values=np.stack((field.real,field.imag),axis=-1).tolist())
    if name=='sphere':
        from .equations import transmission
        ref = .1*transmission(np.array([ka]),2.5-.1j,1.,'exact')[0][0]
        phase = np.exp(2j*ka/.1*(frame(problem['azimuths'],problem['elevations'])[0]@ORIGIN))
        item.update(mie=score(field[:,:2],(phase*ref)[:,None]),
                    cross_m=float(abs(field[:,2:]).max()))
    report('volume_orbits',start,**item)


if __name__=='__main__':
    parser = ArgumentParser()
    parser.add_argument('mode',choices=MODE)
    parser.add_argument('name',choices=CASES)
    parser.add_argument('--count',type=int,default=144)
    parser.add_argument('--cells',type=int,default=8)
    parser.add_argument('--ka',type=float,default=1.48)
    run(**vars(parser.parse_args()))
