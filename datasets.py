from compare import *
import tempfile,subprocess,sys,shutil
from ghost_backend.io.grim import export_result_to_grim
from ghost_backend.geometry.io import build_geometry_text
from ghost_backend.hpc.bundle import create_portable_bundle,verify_portable_bundle
cli=Path('../grim/tools/GHOST/ghost_backend/data_tools/run_cli.py')
def command(*args):
    r=subprocess.run([sys.executable,str(cli),*map(str,args)],capture_output=True,text=True)
    print('cli',args[0],r.returncode,(r.stdout+r.stderr).replace(str(Path.cwd()),'.').strip()[:420])
def grid(path):
    with np.load(path,allow_pickle=False) as a:
        return a['rcs_complex'][:,0,:,:],a['polarizations'],a['frequencies']
def archive(tag,path):
    r=read(tag)['result']
    export_result_to_grim(r,str(path))
    z,p,f=grid(path)
    print(path.name,p,f,'roundtrip',abs(z[:,0]-np.column_stack([field(r,str(pol)) for pol in p])).max())
def make():
    Path('scratch').mkdir(exist_ok=True)
    return Path(tempfile.mkdtemp(dir='scratch'))
def rename():
    for method in ['copy','in-place','separate']:
        d=make()
        archive('mbox',d/'a.grim')
        archive('mrandom7',d/'aa.grim')
        a,b=[(d/f).read_bytes() for f in ['a.grim','aa.grim']]
        dest=d if method!='separate' else d/'copies'
        command('rename',d,'a','aa',*(['--in-place'] if method=='in-place' else ['--output-dir',dest]))
        for p in sorted(dest.glob('*.grim')):
            print(method,p.name,'box' if p.read_bytes()==a else 'polygon' if p.read_bytes()==b else 'other')
def tools():
    opn,frd,delta,joined,csv,back=[make() for _ in range(6)]
    for tag,d,suffix in [('mbox',opn,'OPN'),('mrandom7',frd,'FRD')]:
        archive(tag,d/f'Q_1gap_{suffix}.grim')
    command('subtract',opn,frd,delta)
    for path in delta.glob('*.grim'):
        data,p,f=grid(path)
        print('subtract error',abs(data-grid(next(opn.glob('*.grim')))[0]+grid(next(frd.glob('*.grim')))[0]).max())
    command('convert',opn,csv,'.csv')
    command('convert',csv,back,'.grim')
    for path in back.glob('*.grim'):
        print('csv complex roundtrip error',abs(grid(path)[0]-grid(next(opn.glob('*.grim')))[0]).max())
    data=make()
    values=[]
    for f in [1.,1.03]:
        r=mono(build_geometry_snapshot(*parse_geometry(geo(models['box']))),[f],inc.tolist(),geometry_units='meters')
        save('freq'+str(f),r)
        fn=data/f'Q_{f}GHz.grim'
        export_result_to_grim(r,str(fn))
        values.append(grid(fn)[0])
    command('concat-freqs',data,joined)
    for path in joined.glob('*.grim'):
        got,p,f=grid(path)
        print('join',p,f,'max difference',abs(got-np.concatenate(values,axis=1)).max())
    for name,items in models.items():
        t=geo(items).replace('line0','"a # b"')
        a=parse_geometry(t)
        b=parse_geometry(build_geometry_text(*a))
        print(name,build_geometry_snapshot(*a)==build_geometry_snapshot(*b))
    from roundbody import meridian
    d=make()
    (d/'profile.geo').write_text(geo([bulk(meridian('flat'))]))
    shutil.copy2('bulk.csv',d)
    create_portable_bundle(d/'bundle',solver='bor',settings=dict(FREQUENCIES_GHZ=[1.],GEOMETRY_UNITS='meters'),geometries=[dict(role='BOR',path=str(d/'profile.geo'))])
    print('bundle verified',bool(verify_portable_bundle(d/'bundle')))
    next((d/'bundle').rglob('bulk.csv')).write_text('changed')
    try: verify_portable_bundle(d/'bundle')
    except ValueError as exc: print(type(exc).__name__,str(exc).replace(str(Path.cwd()),'.'))
if __name__=='__main__':
    rename()
    if len(sys.argv)==1: tools()
