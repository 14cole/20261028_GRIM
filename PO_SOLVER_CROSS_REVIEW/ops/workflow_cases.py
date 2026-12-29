"""PO workflow checks, use a clean checkout and the project's Python dependencies.
Set PYTHONPATH to include repository root and tools/GHOST, launch from this directory.
Outputs are disposable. No repository files are touched.
"""
import os
os.environ.update(QT_QPA_PLATFORM='offscreen', OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1')
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import csv, time, json, threading
import numpy as np
from scipy.io import netcdf_file
from PySide6.QtWidgets import QApplication
from GRIM_Backend.po.tab import PoSolverTab
from GRIM_Backend.po.runs import Run
from GRIM_Backend.po.workspace import MeshSurvey
from GRIM_Backend.po.calculation.mesh_estimate import estimate_body_from_mesh as solve
from GRIM_Backend.geometry.surface import read_surface_blocks
from GRIM_Backend.geometry.frames import UNIT_SCALE
from GRIM_Backend.assembly.model import UNIT_SCALE_M, solved_mesh

def plate(p,x=.3, y=.2):
    a,b,c,d=(0,0,0),(x,0,0),(x,y,0),(0,y,0)
    p.write_text('solid plate\n'+''.join('facet normal 0 0 1\nouter loop\n'+
                 ''.join('vertex %.17g %.17g %.17g\n'%v for v in tri)+
                 'endloop\nendfacet\n' for tri in [(a,b,c),(a,c,d)])+'endsolid plate\n')

def zfile(p,val):
    p.write_text('frequency_hz,resistance_ohm,reactance_ohm\n'+
                 ''.join(f'{f},{val},0\n' for f in (1000000000,10000000000)))

def fixture(p,names):
    n=len(names)
    with netcdf_file(str(p),'w') as h:
        for dim,num in [('dim',3),('nodes',3*n),('blocks',n),('elements',1),('chars',32)]:
            h.createDimension(dim,num)
        coord=h.createVariable('coord','d',('dim','nodes'))
        coord[:]=np.vstack([np.array([[0,0,0],[.1,0,0],[0,.1,0]])+[.2*i,0,0] for i in range(n)]).T
        ids=h.createVariable('eb_prop1','i',('blocks',))
        ids[:]=np.arange(1,n+1)
        labels=h.createVariable('eb_names','c',('blocks','chars'))
        labels[:]=np.array(names,'S32').view('S1').reshape(n,32)
        for i in range(n):
            v=h.createVariable('connect'+str(i+1),'i',('elements','dim'))
            v[:]=np.array([[1,2,3]])+3*i
            v.elem_type='TRISHELL3'

def args(mesh,output,units='meters',f=10):
    return dict(mesh=str(mesh),output_grim=str(output),units=units,
                frequencies_ghz=[f],azimuths_deg=[0],elevations_deg=[90],bounces=1)

def db(p):
    with np.load(p) as g: return 10*np.log10(4*np.pi*abs(g['rcs_complex'][0,0,0,0])**2)

def make_tab():
    t=PoSolverTab()
    assert t.ensure_loaded()
    return t,t.workspace

def canonical(u):
    return next(k for k,v in UNIT_SCALE_M.items() if v==UNIT_SCALE[u])

def stamp(p):
    return sha256(Path(p).read_bytes()).hexdigest()

def unit_and_handoff(d):
    rows=[]
    for u,scale in UNIT_SCALE.items():
        mesh=d/(u+'.stl')
        plate(mesh,.3/scale,.2/scale)
        row={'alias':u,'expected':canonical(u)}
        for mode,select in [('current',u),('prototype',canonical(u))]:
            q=d/(u+mode+'.grim')
            solve(**args(mesh,q,select))
            t,w=make_tab()
            w.open_result(str(q))
            w.runs.use_button.click()
            actual=w.units.currentData()
            output=d/(u+mode+'-repeat.grim')
            solve(**args(mesh,output,actual))
            row[mode]=actual
            row[mode+'_delta']=round(db(output)-db(q),7)
            row[mode+'_assembly_valid']=w._body_of(w.runs.current())['units'] in UNIT_SCALE_M
            t.close()
        rows.append(row)
    print('Unit cases',len(rows),'see units.csv')
    with open('units.csv','w') as h:
        out=csv.DictWriter(h,fieldnames=rows[0])
        out.writeheader()
        out.writerows(rows)
    t,w=make_tab()
    p=d/'metersprototype.grim'
    w.open_result(str(p))
    r=w.runs.current()
    original=Path(w._body_of(r)['mesh'])
    assert stamp(original)==r.record['mesh_sha256']
    plate(original,.6,.2)
    records=[]
    t.use_in_assembly.connect(records.append)
    w.assembly_button.click()
    print('Assembly handed off changed mesh',len(records),stamp(records[0]['mesh'])!=r.record['mesh_sha256'],
          'verified lookup',solved_mesh(r.path,records[0]['mesh']))
    q=d/'replacement.grim'
    solve(**args(original,q))
    print('Saved and replacement at 10 GHz, VV',db(p),db(q))
    t.close()

def cut(d):
    p=d/'cut.stl'
    plate(p)
    t,w=make_tab()
    for i in [1,2]:
        q=d/f'cut{i}.grim'
        a=args(p,q,f=i)
        a.update(azimuths_deg=[0,90,180],elevations_deg=[30])
        solve(**a)
        w.open_result(str(q))
    marked=w.runs.current()
    emits=[]
    t.use_in_assembly.connect(lambda v: emits.append(Path(v['response']).stem))
    def guarded():
        visible={run for run,*_ in w.plot.curves()[0]}
        if w.runs.current() in visible:
            w._use_in_assembly()
    for i in (0,1):
        w.plot.at['frequencies'][1].setCurrentIndex(i)
        emits.clear()
        w.assembly_button.click()
        current=tuple(emits)
        emits.clear()
        guarded()
        print('Cut',i+1,marked.name,'visible',[x.name for x in w.plot.for_plotting()[0]],'current',current,'guarded',tuple(emits))
    t.close()

def queued(d):
    p=d/'queue.stl'
    plate(p)
    z=d/'skin.csv'
    zfile(z,100)
    out=d/'queue.grim'
    s=args(p,out)
    s['coating']=str(z)
    run=Run(out,settings=s)
    digest=stamp(z)
    st=z.stat()
    solve(**dict(s,output_grim=str(d/'first.grim')))
    zfile(z,300)
    print('Queue normal edit',run.changed_file())
    os.utime(z,ns=(st.st_atime_ns,st.st_mtime_ns))
    print('Queue preserved timestamp',repr(run.changed_file()),'hash mismatch',digest!=stamp(z))
    solve(**s)
    print('First vs queued',db(d/'first.grim'),db(out))

def collisions(d):
    for mode in ['current','exclusive']:
        folder=d/mode
        folder.mkdir()
        p=folder/'plate.stl'
        plate(p)
        q=folder/'out.grim'
        lock=threading.Barrier(2,timeout=40)
        def write(f):
            r=Run(q)
            def permit(path):
                go=r.may_be_saved()
                lock.wait()
                return go
            if mode=='current':
                return Path(solve(**args(p,q,f=f),may_write=permit)['output'])
            # Fresh staged file in the destination filesystem. No overwrite permission.
            stage=folder/f'pending-{f}.grim'
            solve(**args(p,stage,f=f))
            assert permit(str(q))
            for dest in (q,folder/'out_2.grim'):
                try: os.link(stage,dest)
                except FileExistsError: continue
                return dest
            raise AssertionError('No free result name')
        with ThreadPoolExecutor(2) as pool: returned=list(pool.map(write,[1,2]))
        published=[]
        for qpath in sorted(folder.glob('out*.grim')):
            with np.load(qpath) as z: published.append(float(z['frequencies'][0]))
        print('Publish',mode,[r.name for r in returned],sorted(published))

def loaded_tab(p):
    t,w=make_tab()
    w.mesh.set_path(str(p))
    w._choose_units('meters')
    w._survey=MeshSurvey(str(p),held=True)
    w._survey._thread.join(120)
    assert not w._survey.running() and not w._survey.problem,w._survey.problem
    w._tell_the_skin()
    return t,w

def exo(d):
    p=d/'replica.exo'
    fixture(p,['fin','fin','fin (1)'])
    t,w=loaded_tab(p)
    names=read_surface_blocks(str(p))[2]
    print('Block collision',names,w._survey.blocks)
    z=d/'example.csv'
    zfile(z,376.730313668)
    w.materials.coat(['fin (1)'],str(z))
    s=w.settings()
    print('Assignment',list(s['block_coatings']),[bool(s['block_coatings'][n]) for n in names])
    s.update(frequencies_ghz=[10],azimuths_deg=[0],elevations_deg=[90],bounces=1)
    solve(**s)
    r=Run(s['output_grim'])
    r.read()
    print('Actual coated share',r.record.get('coated_share'),r.material(),db(s['output_grim']))
    t.close()
    p=d/'distinct.exo'
    fixture(p,['fin 1','fin 2','fin 3'])
    out=p.with_suffix('.grim')
    solve(**args(p,out),block_coatings={'fin 1':str(z),'fin 2':None,'fin 3':None})
    print('Single coated share',1/3,db(out))
    p=d/'many.exo'
    labels=[f'panel-{i}' for i in range(32)]
    fixture(p,labels)
    t,w=loaded_tab(p)
    w.materials.coat(labels,str(z))
    w.axes['frequencies_ghz'].show_samples(np.linspace(1,10,256))
    original=w._check_coating
    baseline=w.settings()
    for cache in (False,True):
        timings=[]
        for _ in range(7):
            accepted={}
            calls=[]
            def check(file,f,block):
                key=(file,f)
                if not cache or key not in accepted:
                    accepted[key]=original(file,f,block)
                    calls.append(file)
                return accepted[key]
            w._check_coating=check
            ts=time.process_time()
            s=w.settings()
            timings.append(time.process_time()-ts)
            assert s==baseline
        print('Validation reuse',cache,'calls',len(calls),'median ms',1000*np.median(timings),'sd',1000*np.std(timings))
    t.close()
if __name__=='__main__':
    app=QApplication([])
    with TemporaryDirectory(dir='.') as dd:
        d=Path(dd).resolve()
        unit_and_handoff(d)
        cut(d)
        queued(d)
        collisions(d)
        exo(d)
