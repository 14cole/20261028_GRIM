"""Final four-channel holdouts. Keep completely separate from selection of solver settings."""
from argparse import ArgumentParser
from pathlib import Path
from time import perf_counter

import numpy as np
from scipy.spatial.transform import Rotation

from fullwave import Result,solve
from fullwave.materials import C0
from orchestration.checks.full_wave import bodies
from . import ghost_compare,multipoles
from .metrics import report,score
from .prism_sweeps import pack


# The apparent coordinate frame is intentionally unrelated to every axis
# of a target. Values and resolutions are fixed before running these jobs.
AZ = np.arange(19,dtype=float)*360./19.+6.125
EL = np.array([-63.,-21.75,3.25,26.,52.5])
TX = (133.625,-33.25)
FRAME = Rotation.from_rotvec([1.028,-.475,.37]).as_matrix()
SHIFT = np.array([.126,-.055,.221])
GHOST = dict(recess=1.627,flare=1.273,slope=1.685,annulus=1.445)
CLUSTER = dict(perfect=1.733,resins=1.122,walls=1.31)
L = [(0.025,-.071,.06),(-.084,.028,.011),(.055,.079,-.04)]
RADII = [.039,.031,.046]
ROOT = Path('scratch/holdouts')


def labels():
    return list(GHOST)+[b+s for b in CLUSTER for s in ('-mono','-bi')]


def receive():
    return np.repeat(AZ,len(EL)),np.tile(EL,len(AZ))


def model(name):
    """Profile coordinates are (radius, axial displacement), in meters."""
    if name=='recess':
        wall = [(0.,-.061),(.027,-.061),(.036,.089),(.043,.089),(.039,-.070),(0.,-.070)]
        return [(2,0,0,0,wall)],{},{}
    if name=='flare':
        wall = [(0.,.073),(.027,.064),(.036,-.052),(.054,-.067),(0.,-.067)]
        return [(2,1,0,0,wall)],{},{1:53.+104j}
    if name=='slope':
        # An open resistive shell, with no second face underneath.
        wall = [(.017,.039),(.025,.018),(.064,-.006)]
        return [(1,1,0,0,wall)],{},{1:102.-34j}
    if name=='annulus':
        wall = [(.024,.012),(.052,.012),(.059,-.004),(.055,-.021),(.024,-.021),(.024,.012)]
        return [(3,0,1,0,wall)],dict(solid=(2.35-.102j,1.48-.05j)),{}
    raise ValueError(name)


def spheres(key):
    props = {
        'perfect':[None,None,None],
        'resins':[(2.63-.013j,1.05-.021j),None,(1.62-.04j,1.26-.027j)],
        'walls':[104.-27j,0j,81.+167j],
    }[key]
    rows = []
    for x,r,v in zip(L,RADII,props,strict=True):
        m,z = (v,0j) if isinstance(v,tuple) else (None,v or 0j)
        rows.append(multipoles.Ball(x,r,m,z))
    return rows


def specification(name):
    if name in GHOST:
        return GHOST[name],None
    body,tx = name.split('-')
    return CLUSTER[body],TX if tx=='bi' else None


def inputs(name):
    if name in GHOST:
        [(kind,skin,one,_,line)],d,z = model(name)
        t = bodies.turned(line,80)[:,:,[0,2,1]]*[1.,-1.,1.]
        tag = dict(minus='solid' if one else 'pec',plus='air')
        if kind==1:
            tag = dict(sheet=z[skin])
        elif skin:
            tag['impedance'] = z[skin]
        media = {k:dict(eps=a,mu=b) for k,(a,b) in d.items()}
        return t@FRAME.T+SHIFT,dict(materials=media,blocks={'*':tag})
    tags,regions,meshes = {},{},[]
    for i,b in enumerate(spheres(name.split('-')[0])):
        key = str(i)
        meshes.append(bodies.ball_mesh(b.radius,3)+b.center)
        tags[key] = side = dict(minus='pec',plus='air')
        if b.medium is not None:
            side['minus'] = key
            regions[key] = dict(eps=b.medium[0],mu=b.medium[1])
        elif b.impedance:
            side['impedance'] = b.impedance
    labels = np.repeat(np.arange(len(meshes)),list(map(len,meshes)))
    return (np.vstack(meshes),labels,tuple(tags)),dict(materials=regions,blocks=tags)


def co_rotate(az,el,matrix):
    """Columns of the fixed V/H frame expressed in a local polar basis."""
    r,v,h = bodies.looks_of(az,el)
    local = r@matrix
    a = np.degrees(np.arctan2(local[:,1],local[:,0]))
    e = np.degrees(np.arcsin(np.clip(local[:,2],-1.,1.)))
    s,x,y = bodies.looks_of(a,e)
    np.testing.assert_allclose(local,s,atol=5.e-14)
    q = np.stack([x,y],axis=1)@(np.stack([v,h],axis=1)@matrix).transpose(0,2,1)
    np.testing.assert_allclose(q.transpose(0,2,1)@q,np.broadcast_to(np.eye(2),q.shape),atol=5.e-14)
    return r,90.-e,q


def transform(r,q,diag,shift,ghz):
    a = q.transpose(0,2,1)@(diag[:,:,None]*q)
    phase = np.exp((4j*np.pi*ghz*1.e9/C0)*(r@shift))
    return phase[:,None]*a[:,[0,1,0,1],[0,1,1,0]]


def control(name,high):
    az,el = receive()
    ghz,tx = specification(name)
    if name in GHOST:
        r,t,q = co_rotate(az,el,FRAME)
        angles,idx = np.unique(t,return_inverse=True)
        y = ghost_compare.reference(name,ghz,angles,32 if high else 16,geometry=model(name))
        return transform(r,q,y[idx],SHIFT,ghz)
    balls = spheres(name.split('-')[0])
    return multipoles.fields(balls if high else balls[::-1],ghz,az,el,
                             degree=11 if high else 8,extra=3 if high else 0,tx=tx)


def run(name,mode):
    ghz,tx = specification(name)
    ROOT.mkdir(exist_ok=True,parents=True)
    path = ROOT/(name+'.grim')
    meta = dict(name=name,ghz=ghz,tx=tx)
    shape = (len(AZ),len(EL),1,4)
    if mode=='control':
        start = perf_counter()
        try:
            low = control(name,False)
            split = perf_counter()-start
            high = control(name,True)
        except ValueError as exc:
            return report('no_control',start,reason=str(exc),**meta)
        assert low.shape==high.shape==(len(AZ)*len(EL),4)
        record = Result(AZ,EL,np.array([ghz]),high.reshape(shape),[],tx)
        record.save(path)
        report('control',start,**meta,first_s=split,coarse=pack(low),fine=pack(high),**score(low,high))
        return
    t,kwargs = inputs(name)
    xyz = t[0] if isinstance(t,tuple) else t
    span = float(np.linalg.norm(np.ptp(xyz.reshape(-1,3),axis=0)))
    meta.update(kR=np.pi*ghz*1.e9/C0*span,options=dict(verify=True,threads=4))
    start = perf_counter()
    try:
        out = solve(t,[ghz],AZ,EL,transmitter=tx,options=meta['options'],plan=mode=='plan',**kwargs)
    except ValueError as exc:
        return report('refused',start,**meta,reason=str(exc))
    if mode=='plan':
        return report('plan',start,**meta,details=out)
    f,c = [y.reshape(-1,4) for y in out.comparison()]
    np.testing.assert_array_equal(out.field.reshape(-1,4),f)
    if path.exists():
        with np.load(path) as data:
            ref = data['rcs_complex'].reshape(-1,4)
        try:
            out.require_agreement(path)
            meta['gate'] = 'pass'
        except ValueError as exc:
            meta['gate'] = str(exc)
        meta['scores'] = score(f,ref)
    report('test',start,**meta,coarse=pack(c),fine=pack(f),details=out.diagnostics[0])


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('name',choices=labels())
    p.add_argument('mode',choices=('control','plan','test'))
    run(**vars(p.parse_args()))
