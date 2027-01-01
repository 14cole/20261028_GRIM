"""Can scrambling anonymous STL triangles change a metal assembly?"""
from argparse import ArgumentParser
from itertools import product
from time import perf_counter

import numpy as np
from scipy.spatial.transform import Rotation

from fullwave import solve
from fullwave.topology import prepare_pec,orient,norm,signed_volume
from orchestration.checks.full_wave.bodies import box
from .metrics import report,score


COUNTS = {'pair':(2,1,1),'long':(6,1,1),'brick':(3,2,2),'fan':(2,1,1),
          'opposite':(2,1,1),'partition':(5,1,1),'shell':(3,3,3)}
INVALID = ('point','line','hole','flap','buried-extension')
SCALE = .043
SHIFT = np.array([.027,.063,-.022])


def parts(tag):
    u = box([0.,0.,0.],[1.,1.,1.])
    if tag=='point':
        return [u,u+1.]
    if tag=='line':
        return [u,u+[1.,1.,0.]]
    if tag=='hole':
        return [u[1:],u+[1.,0.,0.]]
    if tag in ('flap','buried-extension'):
        x = 0. if tag=='flap' else 1.
        tri = np.array([[x,.2,.3],[x,.6,.4],[x,.4,1.4]])
        return [u,u+[1.,0.,0.],np.array([tri,tri[::-1]])]
    pieces = []
    for coord in product(*map(range,COUNTS[tag])):
        if tag=='shell' and coord==(1,1,1):
            continue
        t = u+coord
        if coord[0]>0 and tag in ('fan','partition','opposite'):
            a,b,c,d = np.array([t[0,0],t[0,1],t[0,2],t[6,2]])
            q = [a,b,c,d]
            c0 = .25*(a+b+c+d)
            fan = [[q[i-1],q[i],c0] for i in range(4)]
            if tag=='opposite' or tag=='partition' and coord[0]%2==0:
                fan = [[a,b,d],[b,c,d]]
            t = np.concatenate((np.delete(t,[0,6],axis=0),fan))
        pieces.append(t)
    return pieces


def shape(tag,mode,seed,same_rotation=False):
    rng = np.random.default_rng(seed)
    pieces = parts(tag)
    t = np.concatenate(pieces)
    labels = np.repeat(np.arange(len(pieces)),list(map(len,pieces)))
    if mode!='blocked':
        reverse = rng.random(len(t))<.5
        t[reverse] = t[reverse,::-1]
        idx = rng.permutation(len(t))
        t,labels = t[idx],labels[idx]
    # The discovery sweep draws random transforms after shuffling. For
    # paired comparisons, keep the transform independent of ordering.
    rotation = np.random.default_rng(seed) if same_rotation else rng
    transform = Rotation.random(random_state=rotation).as_matrix() if seed%2 else np.eye(3)
    def move(q):
        return (q*SCALE)@transform.T+SHIFT
    ref = None if tag in INVALID else move(box(np.zeros(3),COUNTS[tag]))
    return move(t),labels if mode=='labeled' else None,ref


def field(t,labels):
    item = t if labels is None else (t,labels,tuple('part'+str(j) for j in range(labels.max()+1)))
    return solve(item,[.83],np.arange(0.,360.,15.),[11.,38.],options=dict(threads=1,minimum=320),
                 progress=None)


def run(tag,mode,seed,fields,same_rotation=False):
    t,labels,ref = shape(tag,mode,seed,same_rotation)
    info = dict(name=tag,mode=mode,seed=seed,triangles=len(t),fields=fields,valid=ref is not None)
    if same_rotation:
        info.update(same_rotation=True)
    start = perf_counter()
    try:
        m = prepare_pec(t,labels)
        elapsed = perf_counter()-start
        part,closed = orient(m)
    except ValueError as exc:
        return report('refused',start,reason=str(exc),**info)
    info.update(geometry_s=elapsed,components=len(closed),notes=m.notes,skin=len(part))
    if ref is not None:
        def area(z):
            return norm(np.cross(z[:,1]-z[:,0],z[:,2]-z[:,0])).sum()*.5
        info.update(volume_error=abs(signed_volume(m.triangles)/signed_volume(ref)-1.),
                    area_error=abs(area(m.triangles)/area(ref)-1.))
        if fields:
            try:
                tic = perf_counter()
                test = field(t,labels)
                t1 = perf_counter()-tic
                tic = perf_counter()
                reference = field(ref,None)
                t2 = perf_counter()-tic
            except ValueError as exc:
                return report('unresolved',start,reason=str(exc),**info)
            def samples(f):
                return f.field.reshape(-1,4).view(float).tolist()
            info.update(solve_s=t1,reference_s=t2,solution=samples(test),reference=samples(reference),
                        error=score(test.field,reference.field),dof=test.diagnostics[0]['dof'],
                        reference_dof=reference.diagnostics[0]['dof'],alerts=test.diagnostics[0]['alerts'])
    report('exterior',start,**info)


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('mode',choices=('blocked','shuffled','labeled'))
    p.add_argument('names',nargs='*')
    p.add_argument('--fields',action='store_true')
    p.add_argument('--same-rotation',action='store_true')
    p.add_argument('--seeds',nargs='+',type=int,default=[816,817,818,819])
    args = p.parse_args()
    for case in args.names or list(COUNTS)+list(INVALID):
        for seed in args.seeds:
            run(case,args.mode,seed,args.fields,args.same_rotation)
