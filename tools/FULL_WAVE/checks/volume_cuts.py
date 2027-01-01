"""Long monostatic cuts with changing angular sample counts and exact receive frames."""
from argparse import ArgumentParser
from contextlib import ExitStack
from pathlib import Path
from time import perf_counter,process_time
from unittest.mock import patch

import numpy as np

from fullwave import solve,volume,volume_reuse
from . import ellipsoid
from .metrics import report
from .tensor_reference import R,CENTER,C0,PROFILES,Profile,material,pattern,coefficients
from .volume_series import capture


ANGLE = {
    'sphere': (1440,14.,8,1.1,1.61),
    'mapped': (720,27.,8,1.06,.39),
    'tilted': (360,19.,10,2.e-8,4.e-8),
}
CASES = tuple(ANGLE)
NF = 24


def ranges(name):
    n,el,_,start,end = ANGLE[name]
    return np.arange(n)*360./n,np.array([el]),np.linspace(start,end,NF)


def job(name):
    az,el,x = ranges(name)
    cells = ANGLE[name][2]
    if name=='tilted':
        data = ellipsoid.job(name,cells,x[0],3,True)
        mesh = data['mesh']
        spec = data['materials']['body']
    else:
        mesh = ellipsoid.ball_mesh(R,3)+CENTER
        material0 = PROFILES['constant']
        spec = (dict(eps=2.5-.1j) if name=='sphere' else
                dict(eps=material(material0.eps,'linear'),mu=material(material0.mu,'linear')))
    options = dict(threads=1,volume_cells=cells)
    return dict(mesh=mesh,blocks={'*':dict(minus='body',plus='air')},materials={'body':spec},
                frequencies=x*C0/(2*np.pi*R*1.e9),azimuths=az,elevations=el,
                options=options,progress=None)


def control(name):
    az,el,x = ranges(name)
    if name=='tilted':
        with patch.object(ellipsoid,'directions',return_value=(az,el,None)):
            return np.stack([ellipsoid.target(name,s,True)[0] for s in x],axis=1)
    profile = (Profile((2.5-.1j,0.,0.),(1.,0.,0.)) if name=='sphere' else PROFILES['constant'])
    def exact(s):
        coeff = coefficients(profile,s,degree=24,analytic=True)
        return pattern(coeff,s/R,az,np.full(len(az),el[0]))
    return np.stack([exact(s) for s in x],axis=1)


class Matching(volume_reuse.Starts):
    """Pilot. Keep only a bounded set of actual, repeated incidences."""
    def plan(self,records,budget):
        changes = [r.pop('angular_plan') for r in records]
        count = max(t['estimated_looks'] for t in changes)*2
        if self.columns!=count:
            self.columns = count
            self.grids.clear()
        super().plan(records,budget)
        for r,info in zip(records,changes):
            r['angular_plan'] = info

    def column(self,info,k,direction,polarization,components):
        history = super().column(info,k,direction,polarization,components)
        return None if history and history[-1][0]==k else history


def run(name,mode):
    args = job(name)
    args['options']['volume_prediction'] = mode!='cold'
    work = {}
    with ExitStack() as stack:
        if mode=='trial':
            stack.enter_context(patch.object(volume_reuse,'Starts',Matching))
        stack.enter_context(patch.object(volume.Convolution,'apply',
                                        capture('product',volume.Convolution.apply,work)))
        start,cpu = perf_counter(),process_time()
        out = solve(**args)
        wall,seconds = perf_counter()-start,process_time()-cpu
    field = out.field[:,0]
    assert np.isfinite(field).all() and field.shape==(ANGLE[name][0],NF,4)
    file = f'v_cut_{name}_{mode}.npy'
    np.save(Path('scratch')/file,field,allow_pickle=False)
    report('volume_cuts',start,name=name,mode=mode,wall=wall,cpu_s=seconds,
           profile=work,details=out.diagnostics,file=file)


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('name',choices=CASES)
    p.add_argument('mode',choices=('cold','trial','release'))
    run(**vars(p.parse_args()))
