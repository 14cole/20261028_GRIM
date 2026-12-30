"""Full entry point, preserved decisions, plus optional other-plate refinements."""
import numpy as np, json, time, sys,traceback
from pathlib import Path
from unittest.mock import patch
from ghost_backend.bor import fastener as ft,dispatch as ds
from ghost_backend.geometry.io import parse_geometry,build_geometry_snapshot
from ghost_backend.runs.quality import validate_mesh_convergence_policy
root=Path(__file__).resolve().parent
wave=.299792458/10
looks=np.unique(np.r_[np.arange(0.,90.01,2.5),86,87,88,89,89.5,89.9])
profiles={'metal':(.15,.15,1,1),'large':(.42,.42,1,1),'resin':(.15,.10,3.1-.09j,1),'magnet':(.15,.10,4-.4j,1.2-.3j)}
plugs={'weak':(.12,.02,3-.03j,.003),'half':(.12,.02,3-.03j,.0015)}
def geo(name,count=16,unit='meters'):
    scale=wave/(.0254 if unit=='inches' else 1)
    segs=[];mats=[]
    def add(t,p,flag=0,other=0):
        segs.append((t,flag,other,np.array(p)*scale))
    def arc(r):
        u=np.linspace(0,np.pi/2,count+1)
        p=r*np.array([np.sin(u),np.cos(u)]).T;p[-1,1]=0
        return p
    if name in profiles:
        outer,core,eps,mu=profiles[name]
        if outer==core:add(2,np.vstack([arc(outer),[outer*2,0]]))
        else:
            mats=[(eps,mu)]
            add(3,arc(outer),1)
            add(4,np.vstack([arc(core),[outer,0]]),1)
            add(2,[(outer,0),(outer*2,0)])
    elif name in plugs:
        r,d,eps,change=plugs[name]
        mats=[(eps,1),(eps+change,1)]
        add(3,[(0,0),(r,0)],2)
        add(4,[(0,-d),(r,-d)],2)
        add(5,[(r,0),(r,-d)],1,2)
        add(3,[(r,0),(2*r,0)],1)
        add(4,[(r,-d),(2*r,-d)],1)
    elif name.startswith("guide"):
        lines=(root/'../../../grim/tools/GHOST/GEOMETRY_INPUT_CHEATSHEET.md').resolve().read_text()
        return lines.split('Title: rivet in a coated skin' if name=='guideCoat' else 'Title: rivet\n')[1].split('```')[0].join(['Title: rivet\n','']).replace('Title: rivet\n\n','Title: rivet\n')
    text='Title: '+name+'\n'
    for i,(t,pos,neg,p) in enumerate(segs):
        text+=f'Segment: s{i} {t}\nproperties: {t} 0 0 {pos} {neg}\n'
        for a,b in zip(p,p[1:]):text+=' '.join('%.17g'%x for x in (*a,*b))+'\n'
    text+='IBCS_Resistances:\nDielectrics:\n'
    for i,(eps,mu) in enumerate(mats):
        text+=' '.join(str(x) for x in [i+1,eps.real,eps.imag,mu.real,mu.imag])+'\n'
    return text
def launch(name,count=16,unit='meters',more=False,folder='runs'):
    p=root/folder/f'{name}_{count}_{unit}';p.mkdir(exist_ok=True,parents=True)
    source=geo(name,count,unit)
    (p/'input.geo').write_text(source)
    snap=build_geometry_snapshot(*parse_geometry(source))
    policy=validate_mesh_convergence_policy(None)
    skin,radii,jobs=ft._runs(snap,unit,10,True,policy['fine_factor'])
    native=ds.solve_monostatic_rcs_bor
    fit=ft.endless_skin
    start=time.perf_counter()
    def single(body,freq,angles,**kw):
        idx,withit,fine,_=jobs[single.i];single.i+=1
        path=p/f'{idx}_{"feature" if withit else "plain"}_{"f" if fine else "b"}.npz'
        print(path.relative_to(root),'begin',flush=True)
        out=native(body,freq,angles,**kw)
        z=ft._amplitudes(out)
        meta=out['metadata']
        np.savez(path,z=z,angles=angles,condition=meta.get('condition_est_max',0),n=meta.get('panel_count',0))
        print(path.name,'end',round(time.perf_counter()-start,2),abs(z).max(),flush=True)
        return out
    single.i=0
    def capture(d,r,k,x,a):
        z,e=fit(d,r,k,x,a)
        np.savez(p/f'fit{capture.i}.npz',d=d,r=r,k=k,x=x,a=a,z=z,e=e)
        capture.i+=1
        return z,e
    capture.i=0
    scale=.0254 if unit=='inches' else 1.
    record=dict(name=name,count=count,geometry_units=unit,radii=radii,frequency=10,scale=scale,threshold=ft.MISFIT+ft.MISFIT_PER_WAVELENGTH*skin.size*scale/wave,policy=policy)
    try:
        with patch.object(ds,'solve_monostatic_rcs_bor',single),patch.object(ft,'endless_skin',capture):
            out=ft.solve_fastener_rcs_bor(snap,[10.],looks.tolist(),geometry_units=unit,workers=1)
        m=out['metadata'];record.update(accepted=True,change=m['mesh_convergence']['max_abs_db'],cert=m['mesh_convergence_certified'],gate=m['fastener_in_flat_skin'])
        np.savez(p/'published.npz',z=ft._amplitudes(out),angles=looks)
    except Exception as exc:
        record.update(accepted=False,reason=str(exc));traceback.print_exc()
    (p/'decision.json').write_text(json.dumps(record,indent=2,default=str)+'\n')
    print(name,record['accepted'],record.get('reason',''),round(time.perf_counter()-start,1),flush=True)
    if more and capture.i>=2:refine(p)
def refine(p):
    meta=json.loads((p/'decision.json').read_text());unit=meta['geometry_units']
    snap=build_geometry_snapshot(*parse_geometry((p/'input.geo').read_text()))
    skin,radii,jobs=ft._runs(snap,unit,10,True,meta['policy']['fine_factor'])
    for i,has,fine,body in jobs:
        if i==0:continue
        path=p/f'{i}_{"feature" if has else "plain"}_f.npz'
        if path.exists():continue
        print(path.relative_to(root),'extra',flush=True)
        angles=[*looks,*ft.CHECK_LOOKS]
        o=ds.solve_monostatic_rcs_bor(ft._finer(body,meta['policy']['fine_factor']),[10.],angles,geometry_units=unit,workers=1)
        ds._require_touching_quadrature(o,"fine")
        np.savez(path,z=ft._amplitudes(o),angles=angles,condition=o['metadata'].get('condition_est_max',0))
if __name__=='__main__':
    if sys.argv[1]=='refine':refine(root/'runs'/sys.argv[2])
    else:launch(sys.argv[1],int(sys.argv[2]) if len(sys.argv)>2 else 16,sys.argv[3] if len(sys.argv)>3 else 'meters','more' in sys.argv)
