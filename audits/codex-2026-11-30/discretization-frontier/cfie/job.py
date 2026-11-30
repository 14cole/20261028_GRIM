"""One separately timed job of a Nyström/spectral coated PEC-core test."""
import argparse, json, resource, time
from pathlib import Path
import numpy as np
from scipy.special import jn_zeros
from kress import circle, rectangle, polygon, solve
from reference.coated_reference import bare_fields

here=Path(__file__).resolve().parent
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('case',choices=['round-core','round-outer','round-loss','thin','square-core','square-outer','vac-square','circle-rect'])
p.add_argument('n',type=int);p.add_argument('grade',type=int,default=2,nargs='?')
p.add_argument('ratio',type=float,default=1.,nargs='?')
p.add_argument('--laplace',action='store_true')
p.add_argument('--self-upsample',type=int,default=1)
p.add_argument('--gap-mm',type=float,default=.5)
p.add_argument('--frequency-ghz',type=float)
p.add_argument('--auto-cross',action='store_true')
p.add_argument('--cross-upsample',type=int,default=1)
p.add_argument('--results',type=Path,default=here/'results');a=p.parse_args()
a.results.mkdir(exist_ok=True,parents=True)
c0=299792458.
started=time.perf_counter();fo=fc=so=sc=None;ang=np.arange(0.,360.,2.)
if a.case in ('round-core','round-outer','round-loss','thin'):
    rad=.05
    core=rad-a.gap_mm*.001 if a.case=='thin' else .025
    center=np.array([.002,-.005])
    eps=2.25-.0225j if a.case=='round-loss' else 2.25
    mu=1.
    k0=jn_zeros(0,1)[0]/(core*np.sqrt(eps.real)) if a.case=='round-core' else jn_zeros(0,1)[0]/rad
    freq=a.ratio*c0*k0/(2*np.pi)
    if a.frequency_ghz is not None:freq=a.frequency_ghz*1e9
    if a.auto_cross:
        a.cross_upsample=max(1,int(np.ceil(4*2*np.pi*rad/((rad-core)*a.n))))
    outer=circle(a.n,rad,center)
    inner=circle(a.n,core,center)
    if a.cross_upsample>1:
        fo=circle(a.n*a.cross_upsample,rad,center);fc=circle(a.n*a.cross_upsample,core,center)
    audit=dict(geometry='two exact concentric circular boundaries',center=center.tolist(),
               outer_radius=rad,core_radius=core)
    refkey=None
else:
    mode='core' if a.case in ('square-core','vac-square') else 'outer'
    eps={'square-core':2.25,'square-outer':2.25-.0225j,'vac-square':1.,'circle-rect':1.}[a.case]
    mu=1.
    freq=a.ratio*(c0*np.sqrt(2)/(.1*np.sqrt(eps.real)) if mode=='core' else c0/2*np.hypot(1/.103,1/.088))
    outer=rectangle(a.n,.103,.088,np.array([.003,-.001]),a.grade)
    inner=circle(a.n,.025,np.array([-.004,.002])) if a.case=='circle-rect' else rectangle(a.n,.05,.05,np.array([-.004,.002]),a.grade)
    if a.case!='circle-rect':
        contours=[]
        lines=(here/'fixtures'/(a.case+'.geo')).read_text().splitlines()
        for line in lines:
            if line.startswith('IBCS'):break
            if line.startswith('Segment:'):contours.append([])
            elif contours and line and not line.startswith('properties:'):
                contours[-1].append([float(t) for t in line.split()[:2]])
        o,c=(np.array(v)[::-1] for v in contours)
        material=[float(t) for t in lines[-1].split()]
        if complex(*material[1:3])!=eps or complex(*material[3:5])!=mu:raise ValueError("fixture medium disagrees")
        outer=polygon(o,a.n,a.grade);inner=polygon(c,a.n,a.grade)

    if a.cross_upsample>1:
        size=a.n*a.cross_upsample;fo=rectangle(size,.103,.088,np.array([.003,-.001]),a.grade)
        fc=circle(size,.025,np.array([-.004,.002])) if a.case=='circle-rect' else rectangle(size,.05,.05,np.array([-.004,.002]),a.grade)
    if a.self_upsample>1:
        size=a.n*a.self_upsample;so=rectangle(size,.103,.088,np.array([.003,-.001]),a.grade)
        sc=circle(size,.025,np.array([-.004,.002])) if a.case=='circle-rect' else rectangle(size,.05,.05,np.array([-.004,.002]),a.grade)
    audit=dict(geometry='literal .103 x .088 m rectangle at (.003,-.001) with a .05 x .05 m square or diameter .05 circle at (-.004,.002)',
               inner_shape='circle' if a.case=='circle-rect' else 'square')
    refkey={'square-core':'square_lossless_core','square-outer':'square_lossy_outer',
            'vac-square':'square_vacuum_core','circle-rect':'circle_vacuum_outer'}[a.case]+f'_{a.ratio:g}'
fields,diag=solve(outer,inner,freq,eps,mu,ang,fo,fc,so,sc,a.laplace)
name=f'{a.case}-n{a.n}-g{a.grade}-r{a.ratio:g}'
if a.laplace:name+='-laplace'
if a.self_upsample>1:name+=f'-self{a.self_upsample}'
if a.frequency_ghz is not None:name+=f'-f{a.frequency_ghz:g}'
if a.gap_mm!=.5:name+=f'-d{a.gap_mm:g}'
if a.auto_cross:name+='-auto'
if a.cross_upsample!=1:name+=f'-up{a.cross_upsample}'
np.savez_compressed(a.results/(name+'.npz'),TE=fields['TE'],TM=fields['TM'],angles_deg=ang,
                    outer_nodes=outer.xy,core_nodes=inner.xy)
elapsed=time.perf_counter()-started
peak=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024
if refkey:
    with np.load(here/'reference'/(refkey+'.npz')) as z:
        reference={key:z[key] for key in ('TE','TM')}
        assert np.array_equal(ang,z['angles_deg'])
else:
    reference=bare_fields(freq,core,rad,eps,mu,ang,center)
err={p:float(np.max(np.abs(fields[p]-reference[p]))/np.max(np.abs(reference[p]))) for p in fields}
record=dict(case=a.case,n_per_contour=a.n,grade=a.grade,ratio=a.ratio,freq_hz=freq,cross_upsample=a.cross_upsample,eps=[complex(eps).real,complex(eps).imag],mu=mu,ref=refkey or 'independent analytic series',
            solve_and_export_s=elapsed,peak_process_mib=peak,geometry=audit,diagnostics=diag,error_peak=err)
(a.results/(name+'.json')).write_text(json.dumps(record,indent=2)+'\n')
print(name,err,round(elapsed,3),round(peak,1), {p:round(v['cond1'],1) for p,v in diag.items()})
