"""Resumable, one host, local-only historical comparison. No remote task payloads."""
import argparse, datetime, hashlib, io, json, os, subprocess, sys, tempfile, zipfile
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from host import machine, exclusive, require, measure
import numpy as np

PINS={
'A':('6a1e8a5af4982c1942a7472cff0f82a1ed533bf7','2110925bd75a21fbc345a344d414eb267472bf5e'),
'B':('8b7f11c267c0ea1b7b5ba757f4e645ae466cac84','4293162835af4bbfe2cc479be218aca114d2c9e9'),
'C':('9031e3af37857db4cd78c330b57722d0f03885a4','dd7d372d3ad4619c20c3316508ff661fc354b56c')}
CASES=dict(metal=2.15,magnet=1.56,pair=1.45,coat=1.55,grain=1.13,sheet=1.22,gap=1.,dielectric=1.46,airfoil=1.)
GROUPS=dict(control=list(CASES.items()),sweep=[('airfoil',float(f)) for f in range(1,11)])
# The 1 GHz control is reused in the sweep, and vice versa.
def jobs(group):
    for rep,order in enumerate(('ABC','BCA','CAB'),1):
        for name,freq in GROUPS[group]:
            for arm in order:
                yield (name,freq,rep,arm)

def digest(data):
    return hashlib.sha256(data).hexdigest()

def encode(data):
    return json.dumps(data,sort_keys=True,allow_nan=False,separators=(',',':')).encode()

def recipe():
    return {f.name:digest(f.read_bytes()) for f in
            [*(HERE.glob('*.py')),*(HERE.parent/'fixtures').glob('*.geo')]}

def publish(path,data):
    # Write and sync a complete file before a same-volume atomic, no-clobber link.
    with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as f:
        tmp=Path(f.name)
        f.write(encode(dict(data=data,sha=digest(encode(data)))))
        f.flush()
        os.fsync(f.fileno())
    try:
        os.link(tmp,path)
    finally:
        tmp.unlink()

def restore(path):
    require(not path.is_symlink(),'symlink checkpoint')
    obj=json.loads(path.read_bytes())
    require(obj['sha']==digest(encode(obj['data'])),'checkpoint changed')
    return obj['data']

def export(repo,arm,dest):
    commit,tree=PINS[arm]
    def git(*args):
        return subprocess.check_output(['git','--no-lazy-fetch','--no-replace-objects','-c','core.autocrlf=false','-C',str(repo),*args])
    require(git('rev-parse',commit+':tools/GHOST').decode().strip()==tree,'wrong tree')
    archive=zipfile.ZipFile(io.BytesIO(git('archive','--format=zip',commit,'tools/GHOST')))
    require(not dest.exists(),'export already exists')
    # Check Git's own contents against ls-tree, including native binaries.
    tracked={}
    for row in git('ls-tree','-r','-z',tree).split(b'\0'):
        if not row:continue
        fields,rel=row.split(b'\t',1)
        mode,kind,oid=fields.split()
        require(kind==b'blob' and mode in (b'100644',b'100755'),'non-file Git object')
        tracked[rel.decode()]=oid.decode()
    for member in archive.infolist():
        if member.is_dir():continue
        name=member.filename.removeprefix('tools/GHOST/')
        require(name in tracked and not any(part in ('','..','.') for part in name.split('/'))
                and '\\' not in name and ':' not in name,'unexpected file')
        content=archive.read(member)
        require(hashlib.sha1(b'blob '+str(len(content)).encode()+b'\0'+content).hexdigest()==tracked.pop(name),
                'export content differs from pinned tree')
        target=dest/name
        target.parent.mkdir(parents=True,exist_ok=True)
        with target.open('xb') as stream:stream.write(content)
    require(not tracked,'incomplete export')

def validate(row,job,identity):
    name,freq,rep,arm=job
    r=row['result']
    require(row['campaign']==identity and tuple(row['job'])==job and row['pin']==PINS[arm][0],'job mismatch')
    require((r['case'],r['frequency'],r['mode'])==(name,freq,'automatic'),'result mismatch')
    a=np.asarray(r['values'],dtype=np.float64)
    require(a.shape==(361,4) and np.isfinite(a).all() and digest(a.tobytes())==r['field_sha'],'corrupt fields')
    require(r['seconds']>0 and r['peak']>0,'missing telemetry')
    return row

def run(opts):
    directory=opts.out.resolve()
    directory.mkdir(parents=True,exist_ok=True)
    with exclusive(directory), tempfile.TemporaryDirectory(prefix='ghost-abc-') as tmp:
        cfg=dict(schema=1,threads=opts.threads,cap=opts.cap,machine=machine(),code=recipe(),pins=PINS)
        ident=digest(encode(cfg))
        sign=directory/'campaign.json'
        if not sign.exists():
            require(not list(directory.glob('*.json')),'missing manifest')
            publish(sign,cfg)
        require(digest(encode(restore(sign)))==ident,'host, dependencies, cap or harness changed')
        count=0
        for job in jobs(opts.group):
            name,freq,rep,arm=job
            f=directory/f'{name}-{freq:g}-{rep}-{arm}.json'
            if f.exists():
                validate(restore(f),job,ident)
                continue
            if count>=opts.limit:break
            with tempfile.TemporaryDirectory(dir=tmp) as cell:
                root=Path(cell)/arm
                export(opts.repo,arm,root)
                out=Path(cell)/'result.json'
                args=[name,str(freq),str(opts.threads),str(out)]
                utc=datetime.datetime.now(datetime.timezone.utc).isoformat()
                print('Starting',f.name,flush=True)
                # Keep failed logs local and immutable. They can contain system paths.
                file=directory/('log-'+os.urandom(12).hex()+'.txt')
                metric=measure(root,file,opts.cap,3600,args)
                record=dict(result=json.loads(out.read_bytes()),pin=PINS[arm][0],campaign=ident,
                            job=job,resources=metric,started=utc)
                publish(f,validate(record,job,ident))
                validate(restore(f),job,ident)
                count+=1
        print('New verified jobs',count)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('group',choices=GROUPS)
    p.add_argument('--threads',type=int,choices=(1,4),default=4)
    p.add_argument('--cap',type=int,choices=range(4,17),default=12)
    p.add_argument('--repo',type=Path)
    p.add_argument('--out',type=Path)
    p.add_argument('--limit',type=int,default=1)
    p.add_argument('--run',action='store_true')
    opts=p.parse_args()
    if not opts.run:
        print(len(list(jobs(opts.group))),'planned single-frequency jobs. No launch.')
    else:
        if not (opts.repo and opts.out and opts.limit>0):p.error('need repo, out and a positive job limit')
        run(opts)
