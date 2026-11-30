"""Fresh-process dual-channel GHOST comparison on independent, literal polygon inputs."""
import argparse
from pathlib import Path
import sys
import json
import resource
from time import perf_counter
import traceback
import numpy as np

HERE=Path(__file__).resolve().parent
FREQ=3.
FREQUENCIES=[FREQ]
ANGLES=np.arange(0.,360.,2.)
WAVELENGTH=299792458./(FREQ*1e9)


def shape(name):
    if name=='circle':
        t=2*np.pi*np.arange(48)/48
        return np.array([.007,-.004])+.049*np.column_stack([np.cos(t),np.sin(t)]),True
    if name=='notch':
        return np.array([[-.061,-.034],[.069,-.034],[.063,.035],[.024,.036],[.008,-.012],[-.017,.041],[-.057,.033]]),True
    return np.array([[-.052,-.012],[.061,.013]]),False


def encode(name, treatment, resolution, layers, ratio):
    vertices,closed=shape(name)
    if closed: vertices=vertices[::-1]  # GHOST closed conducting boundaries are clockwise.
    ends=np.roll(vertices,-1,axis=0) if closed else vertices[1:]
    starts=vertices if closed else vertices[:-1]
    d=ends-starts
    lengths=np.linalg.norm(d,axis=1)
    tangent=d/lengths[:,None]
    if closed:
        turns=np.arccos(np.clip(np.sum(tangent*np.roll(tangent,1,axis=0),axis=1),-1,1))
        corners=np.rad2deg(turns)>25
    else:
        corners=np.ones(len(vertices),bool)
    if treatment=='all':corners[:]=True
    if treatment in ('notchtip','outertips'):
        prev=np.roll(tangent,1,axis=0)
        positive=prev[:,0]*tangent[:,1]-prev[:,1]*tangent[:,0]>0
        corners &= positive if treatment=='notchtip' else ~positive
    lines=[]; all_lengths=[]
    for i,(a,b,length) in enumerate(zip(starts,ends,lengths)):
        if treatment in ('ref','stock','auto'):
            v=[a,b]
        else:
            n=int(np.ceil(resolution*length/WAVELENGTH))
            breaks=set(np.linspace(0.,1.,n+1))
            if treatment in ('graded','all','notchtip','outertips'):
                end_scale=(.5 if n==1 and corners[i] and corners[(i+1)%len(vertices)] else 1.)/n
                for j in range(1,layers+1):
                    frac=end_scale*ratio**j
                    if corners[i]:breaks.add(frac)
                    if corners[(i+1)%len(vertices)]:breaks.add(1-frac)
            ts=np.array(sorted(breaks))
            vs=a+(b-a)*ts[:,None]
            vs[0],vs[-1]=a,b
            v=vs
        for p,q in zip(v,v[1:]):
            lines.append(' '.join(format(z,'.17g') for z in (*p,*q)))
            all_lengths.append(float(np.linalg.norm(q-p)))
    ty=1 if name=='sheet' else 2
    ibc=40 if ty==1 else 0
    sub=resolution if treatment in ('ref','stock') else 0 if treatment=='auto' else 1
    geo='\n'.join([f'Title: independent {name} geometry',f'Segment: boundary {ty}',f'properties: {ty} {sub} {ibc} 0 0',*lines,'IBCS_Resistances:',*(['40 constant 95 -12 0 0'] if ty==1 else []),'Dielectrics:',''])
    return geo,len(lines),min(all_lengths),int(corners.sum())


def main():
    par=argparse.ArgumentParser(description=__doc__)
    par.add_argument('checkout',type=Path)
    par.add_argument('name',choices=['circle','notch','sheet','openpec'])
    par.add_argument('treatment',choices=['ref','uniform','graded','all','notchtip','outertips','stock','auto'])
    par.add_argument('resolution',type=int)
    par.add_argument('p',type=int)
    par.add_argument('--layers',type=int,default=0)
    par.add_argument('--ratio',type=float,default=.35)
    par.add_argument('--backend',choices=['dense','compressed'],default='dense')
    par.add_argument('--q',type=int,default=0)
    par.add_argument('--out',type=Path,default=HERE/'results')
    a=par.parse_args()
    out=a.out;out.mkdir(parents=True,exist_ok=True)
    key=f'{a.name}_{a.treatment}{a.resolution}_p{a.p}_l{a.layers}_r{a.ratio:g}_{a.backend}_q{a.q}'
    sys.path.insert(0,str(a.checkout.resolve()/'tools/GHOST'))
    from ghost_backend.geometry.io import parse_geometry,build_geometry_snapshot
    from ghost_backend.twod.solver import solve_monostatic_rcs_2d
    from ghost_backend.execution.options import cpu_allocation_scope
    geo,primitive_count,short,ncorner=encode(a.name,a.treatment,a.resolution,a.layers,a.ratio)
    (out/(key+'.geo')).write_text(geo)
    t=perf_counter()
    opts=dict(mesh_strategy='global',mesh_grading=a.treatment in ('stock','auto'),basis_order=a.p,assembly_threads=1,
              blas_threads=1,factorization=a.backend,rhs_compression='off',angle_batch_size=128,far_quadrature_order=a.q)
    rr=dict(case=a.name,treatment=a.treatment,resolution=a.resolution,order=a.p,fac=a.backend,layers=a.layers,
            ratio=a.ratio,primitive_count=primitive_count,shortest_m=short,ncorners=ncorner,options=opts)
    try:
        snap=build_geometry_snapshot(*parse_geometry((out/(key+'.geo')).read_text()))
        with cpu_allocation_scope(1):
            ans=solve_monostatic_rcs_2d(snap,FREQUENCIES,ANGLES.tolist(),geometry_units='meters',strict_quality_gate=True,
                                         compute_condition_number=True,execution_options=opts)
        native=perf_counter()-t
        md=ans['metadata']
        fields={'angles':ANGLES}
        for ch,pol in [('VV','TE'),('HH','TM')]:
            rows=ans['co_solved_samples'][ch]
            fields[pol]=np.array([complex(v['rcs_amp_real'],v['rcs_amp_imag']) for v in rows])
            fields['residual_'+pol]=np.array([v['linear_residual'] for v in rows])
        if a.name=='circle':
            from ghost_backend.validation.cylinder import pec_cylinder_backscatter_amplitude as bare
            shift=np.array([.007,-.004])
            d=np.column_stack([np.cos(np.deg2rad(ANGLES)),np.sin(np.deg2rad(ANGLES))])
            for pol in ('TE','TM'):fields['series_'+pol]=bare(.049,3e9,pol)*np.exp(4j*np.pi/WAVELENGTH*d@shift)
        np.savez_compressed(out/(key+'.npz'),**fields)
        rr.update(status='pass',panels=md.get('panel_count'),unknowns=md.get('dense_largest_system'),
                  outer_s=native,condition=md.get('condition_number'),max_residual=md.get('residual_norm_max'),
                  quality=md.get('quality_gate'),numeric_metadata={k:v for k,v in md.items() if any(w in k for w in ['condition','compressed','factorization','dense_largest','formulations'])})
    except Exception as exc:
        rr.update(status='rejected',message=str(exc),type=type(exc).__name__,outer_s=perf_counter()-t)
    rr['peak_mib']=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024.
    (out/(key+'.json')).write_text(json.dumps(rr,default=str,indent=2)+'\n')
    print(key,rr['status'],round(rr['outer_s'],3),rr.get('panels'),rr.get('message','')[:130],flush=True)
if __name__=='__main__':main()
