from reference import *
from pathlib import Path
import warnings,time,gzip,json
from ghost_backend.geometry.io import parse_geometry, build_geometry_snapshot
from ghost_backend.twod import solver as s
from ghost_backend.bor.dispatch import solve_monostatic_rcs_bor as bor
mono=s.solve_monostatic_rcs_2d
bi=s.solve_bistatic_rcs_2d
cert=s.solve_monostatic_rcs_2d_certified
bc=s.solve_bistatic_rcs_2d_certified
survey=s.solve_monostatic_rcs_2d_survey
def geo(items,n=0,mat=None,surf=None,scale=1):
    surfaces={1:'surface.csv',2:'linear 50 10 250 -30',3:'cosine 50 10 250 -30',4:'exp 50 10 250 -30',5:f'thin_dielectric {scale*.0005} 3'}
    materials={1:'bulk.csv',2:'3.1 -0.03 1 0',3:'2 0 1 0'}
    if mat: materials.update(mat)
    if surf: surfaces.update(surf)
    text='Title: synthetic\n'
    for i,(typ,law,a,b,p) in enumerate(items):
        text+=f'\nSegment: line{i} {typ}\nproperties: {typ} {n} {law} {a} {b}\n'
        for u,v in zip(p,p[1:]):
            text+=' '.join(f'{x*scale:.16g}' for x in (*u,*v))+'\n'
    text+='\nIBCS_Resistances:\n'
    ls=set(i[1] for i in items)-{0}
    for j in sorted(ls): text+=f'{j} {surfaces[j]}\n'
    text+='\nDielectrics:\n'
    for j in sorted(({x for i in items for x in i[2:4]}|({3} if 5 in ls else set()))-{0}):
        text+=f'{j} {materials[j]}\n'
    return text

def default(x):
    if isinstance(x,np.ndarray): return x.tolist()
    if isinstance(x,complex): return [x.real,x.imag]
    if isinstance(x,np.generic): return x.item()
    return str(x)
def save(tag,obj):
    data=json.dumps(obj,default=default,ensure_ascii=False).replace(str(Path.cwd()),'.')
    Path('raw/'+tag+'.json.gz').write_bytes(gzip.compress(data.encode(),mtime=0))
def read(tag):
    return json.loads(gzip.decompress(Path('raw/'+tag+'.json.gz').read_bytes()))
def run(tag,text,fn=mono,angles=inc,obs=rx,units='meters',**kw):
    events=[]
    doc=dict(text=text,solver=fn.__name__,angles=angles,units=units,kw=kw,events=events)
    args=[list(angles)]
    if 'bistatic' in fn.__name__:
        args+=[list(obs)]
        doc.update(obs=obs)
    start=time.perf_counter()
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter('always')
        try:
            snap=build_geometry_snapshot(*parse_geometry(text))
            doc['result']=fn(snap,[1.],*args,geometry_units=units,material_base_dir='.',progress_callback=lambda *x:events.append(x),**kw)
        except Exception as e:
            doc['error']=str(e)
        doc['warnings']=[str(u.message) for u in w]
    doc['seconds']=time.perf_counter()-start
    save(tag,doc)
    print(tag,round(doc['seconds'],3),doc.get('error','ok'),flush=True)
    return doc.get('result',{})
strip=[(1,5,0,0,cases['sheet1'][0][-1])]
models=dict(cases,thin=strip)
if __name__=='__main__':
    for name,items in models.items():
        for fn,pre in [(mono,'m'),(bi,'b')]:
            run(pre+name,geo(items,-64),fn)
