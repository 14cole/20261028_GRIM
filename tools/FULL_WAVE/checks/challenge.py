"""All awkward STL inputs, with separate reference generation and error scoring.

Use --prepare or --solve on each name or omit names to process all in child
processes. The default compares saved fields and emits a separate miss list.
"""
from __future__ import annotations
import argparse
import csv
import json
from pathlib import Path
import subprocess
import sys
from time import perf_counter

import numpy as np

from fullwave import solve
from .metrics import report,score
from .odd import CLEAN
from .ghost_compare import reference
from orchestration.checks.full_wave import bodies

SCRATCH = Path('scratch')
INPUT = SCRATCH/'fixtures'
INVALID = {'boxes_meet_at_corner','boxes_meet_at_edge','can_one_triangle_missing'}
SHEET = {'can_without_lid','open_square_plate'}
ROUNDS = {'can_without_lid','two_balls_apart'}
AZ,EL = np.unique(bodies.AZ),np.unique(bodies.EL)
NAMES = ('VV','HH','VH','HV')


def reference_kind(name):
    if name in INVALID:
        return 'expected refusal'
    if name in ROUNDS:
        return 'GHOST meridian' if name=='can_without_lid' else 'vector spherical multipoles'
    if name.startswith('can_'):
        return 'GHOST can'
    if name=='ball_in_ball':
        return 'Mie sphere'
    if name in CLEAN:
        return 'finer mesh of independent exterior'
    return 'finer mesh'


def meridian(name,ghz,panels):
    if name=='two_balls_apart':
        from .multipoles import fields,Ball
        pair = [Ball((0.,height,0.),.1) for height in (0.,.4)]
        return fields(pair,ghz,bodies.AZ,bodies.EL,degree=7 if panels==16 else 11)
    parts = [(1,0,0,0,bodies.CAN[1:])]
    r,v,h = bodies.looks_of(bodies.AZ,bodies.EL)
    theta,idx = np.unique(np.round(np.degrees(np.arccos(np.clip(r[:,1],-1.,1.))),10),return_inverse=True)
    f = reference(name,ghz,theta,panels,geometry=(parts,{},{}))[idx.ravel()]
    # H about the positive y axis, V = H x r. On axis the Jones matrix is scalar.
    tangent = np.cross([0.,1.,0.],r)
    length = np.linalg.norm(tangent,axis=1)
    tangent[length<1.e-10] = h[length<1.e-10]
    tangent /= np.linalg.norm(tangent,axis=1)[:,None]
    axes = np.stack([np.cross(tangent,r),tangent],axis=1)
    turn = np.stack([v,h],axis=1)@axes.transpose(0,2,1)
    result = (turn*f[:,None,:])@turn.transpose(0,2,1)
    return result[:,[0,1,0,1],[0,1,1,0]]


def canned(name,ghz):
    if name=='ball_in_ball':
        fv = bodies.ball_field(.1,ghz)
        return np.tile([fv,fv,0.,0.],(len(bodies.AZ),1))
    if name.startswith('can_') and name not in ROUNDS:
        with np.load(INPUT/'can.npz') as d:
            np.testing.assert_array_equal(d['az'],bodies.AZ)
            return d['field'][:,list(d['ghz']).index(ghz)]
    return None


def field(grid):
    return grid.field[:,:,0,:].swapaxes(0,1).reshape(-1,4)


def output(name,prepare,tag):
    stage = ('control' if tag=='standard' else 'control-'+tag) if prepare else tag
    return SCRATCH/f'odd-{stage}-{name}.npy'


def trial(name,prepare,tag,options):
    ghz = .5 if name=='ball_in_ball' else .75
    job = dict(name=name,ghz=ghz,comparison=reference_kind(name),prepare=prepare)
    path = output(name,prepare,tag)
    if prepare:
        if name in INVALID:
            return
        z = canned(name,ghz)
        if z is not None:
            np.save(path,z)
            return
        if name in ROUNDS:
            coarse = meridian(name,ghz,16)
            start = perf_counter()
            fine = meridian(name,ghz,32)
            report('meridian',start,**job,**score(coarse[:,:2],fine[:,:2]))
            np.save(path,fine)
            return
    obj = INPUT/(name+'.stl')
    units = 'mm' if name=='can_in_millimeters' else 'm'
    if prepare and name in CLEAN:
        obj = CLEAN[name]()
    blocks = {'*':dict(sheet=0.)} if name in SHEET else None
    call = dict(quality='fine') if prepare else options
    start = perf_counter()
    try:
        out = solve(obj,[ghz],AZ,EL,blocks=blocks,units=units,options=call,progress=None)
    except ValueError as exc:
        report('refused',start,**job,options=call,reason=str(exc))
        if name not in INVALID:
            raise
        return
    if name in INVALID:
        raise AssertionError(f'{name} passed a closed-body solve')
    pred = field(out)
    ref = None if prepare else np.load(output(name,True,tag))
    metric = {} if ref is None else score(pred[:,:2],ref[:,:2])
    report('challenge',start,**job,options=call,details=out.diagnostics[0],**metric)
    np.save(path,pred)


def summary(name,tag,writer):
    if name in INVALID:
        return
    pred = np.load(output(name,False,tag))
    ref = np.load(output(name,True,tag))
    pred = pred[:,:ref.shape[1]]
    peak = abs(ref).max()
    err = 20*np.log10(np.maximum(abs(pred)/peak,1.e-15)/np.maximum(abs(ref)/peak,1.e-15))
    null = abs(ref)<1.e-12*peak
    for i,j in np.argwhere((abs(err)>3.)&(~null)):
        writer.writerow([name,bodies.AZ[i],bodies.EL[i],NAMES[j],f'{err[i,j]:.7g}',
                         int(abs(ref[i,j])<.01*peak),f'{abs(pred[i,j]-ref[i,j]):.8g}'])
    print(json.dumps(dict(name=name,comparison=reference_kind(name),channels=NAMES[:ref.shape[1]],
                          numerical_nulls=int(null.sum()),null_max_m=float(abs(pred[null]).max(initial=0.)),
                          **score(pred[~null],ref[~null]))))


if __name__=='__main__':
    p = argparse.ArgumentParser()
    action = p.add_mutually_exclusive_group()
    action.add_argument('--prepare',action='store_true')
    action.add_argument('--solve',action='store_true')
    p.add_argument('--tag',default='standard')
    p.add_argument('--options',type=json.loads,default={})
    p.add_argument('--misses',default='results/challenge_misses.csv')
    p.add_argument('names',nargs='*')
    args = p.parse_args()
    names = args.names or list(bodies.odd_meshes())
    if not set(names)<=set(bodies.odd_meshes()):
        p.error("Unknown fixture name")
    if not (args.prepare or args.solve):
        with Path(args.misses).open('w',newline='') as out:
            w = csv.writer(out,lineterminator='\n')
            w.writerow(['case','az_deg','el_deg','channel','prediction_minus_control_dB','weak','difference_m'])
            for name in names:
                summary(name,args.tag,w)
    elif len(names)==1:
        trial(names[0],args.prepare,args.tag,args.options)
    else:
        for name in names:
            subprocess.run([sys.executable,'-m','checks.challenge','--prepare' if args.prepare else '--solve',
                            '--options',json.dumps(args.options),'--tag',args.tag,name],check=True)
