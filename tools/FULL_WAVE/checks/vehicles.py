"""Run the pinned accuracy review drawings through the public solver."""
from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tarfile
from time import perf_counter,process_time

import numpy as np

from fullwave import solve
from .metrics import peak_mib,processor
from .host_load import sample,interval

COMMIT = '3a24b0fa18d9957d63466f554bdc97f2c4ed7163'
SUBTREE = 'orchestration/reviews/accuracy_goal'
ROOT = Path('scratch/accuracy_goal')
WORK = Path('scratch/vehicles')
NAMES = ('canards','codex','cruciform','cruise')
GHZ = (1.5,3.)
RADII = dict(canards=.0762,cruise=.1016)
Z = [1.4,65.]
AZ = np.arange(-90.,91.)
EL = np.arange(0.,31.,10.)
CHANNELS = ('VV','HH','VH','HV')
MODELS = [(n,'pec',g) for n in NAMES for g in GHZ]+[
    (n,m,1.5) for n in RADII for m in ('body','all')]
CONTROLS = {f'{n}-{m}-{g:g}':(n,m,g) for n,m,g in MODELS}
FINE = {'fine-'+k:v for k,v in CONTROLS.items()}
REFERENCED = CONTROLS | FINE


def reference_path(name,mode,g):
    if mode=='pec':
        return f'references/{name}_{g:g}.npz'
    return f'references_coated/{name}_{mode}_{g:g}.npz'


def inputs():
    return (['full_wave.md']+[f'drawings/cad_{n}.npy' for n in NAMES]+
            [reference_path(*args) for args in MODELS])


def fetch():
    """Read only the review inputs. Leave the working tree and refs alone."""
    ROOT.mkdir(exist_ok=True,parents=True)
    repo = Path('../..').resolve()
    def git(*args):
        subprocess.run(['git',*args],cwd=repo,check=True)
    git('fetch','--depth=1','--filter=blob:none','--no-tags','--no-write-fetch-head','origin',COMMIT)
    archive = (ROOT/'review.tar').resolve()
    git('archive','--format=tar','-o',str(archive),f'{COMMIT}:{SUBTREE}',*inputs())
    with tarfile.open(archive) as tar:
        for name in inputs():
            item = tar.getmember(name)
            if not item.isfile():
                raise ValueError(name)
            data = tar.extractfile(item).read()
            dest = ROOT/name
            dest.parent.mkdir(exist_ok=True,parents=True)
            dest.write_bytes(data)
    archive.unlink()


def reference(name,mode,g):
    path = ROOT/reference_path(name,mode,g)
    with np.load(path,allow_pickle=False) as z:
        value,n = z['F'],int(z['N'])
    if value.shape!=(len(AZ)*len(EL),2) or not np.isfinite(value).all():
        raise ValueError(f'Bad control {path}')
    return value,n,sha256(path.read_bytes()).hexdigest()


def drawing(name):
    return np.load(ROOT/f'drawings/cad_{name}.npy',allow_pickle=False)


def orient(t):
    # The review tab puts CAD +z on +Y. CAD +y is +X, CAD +x is +Z.
    # Both signs of V are used once on transmit and once on receive.
    return np.ascontiguousarray(t[:,:,[1,2,0]])


def archive_order(a):
    """Angles in the reference vary fastest from the nose to the tail."""
    return a[::-1,:,0,:].transpose(1,0,2).reshape(-1,4)


def skin(t,mode):
    if mode=='pec':
        return t,{}
    return t,dict(blocks={'*':dict(plus='air',minus='pec',impedance=Z)})


def original(name,mode,g):
    t = orient(drawing(name))
    if mode=='body':
        # The airframe wall ends just inside the smallest fin-face radius.
        r = np.linalg.norm(t[:,:,[0,2]],axis=2).max(axis=1)
        fin = r>RADII[name]+.0001
        if int(fin.sum())!={'cruise':120,'canards':160}[name]:
            raise ValueError('Unexpected drawing dimensions')
        mesh = (t,fin.astype(np.int32),('body','fins'))
        spec = dict(blocks=dict(body=dict(minus='pec',plus='air',impedance=Z),
                                fins=dict(minus='pec',plus='air')))
    else:
        mesh,spec = skin(t,mode)
    opts = dict(threads=4,algorithm='axial' if mode=='pec' else 'symmetric',
                spacing=.115 if g==1.5 else .154,grading=.50,
                fin_refine=True,tip_refine=True,share=.01,
                scratch_dir=str(WORK),scratch_gb=10.,pack_scratch=True,
                cache_waves=True)
    return mesh,spec,opts


def case(tag):
    if tag in REFERENCED:
        name,mode,g = REFERENCED[tag]
        mesh,spec,opts = original(name,mode,g)
        if tag in FINE:
            opts.update(spacing=.085 if g==1.5 else .115,grading=.425,quality='fine',
                        scratch_gb=23.)
        return mesh,spec,opts,g,AZ,EL
    from .vehicle_sizes import experiment
    return experiment(tag)


def grid_digest(a):
    return sha256(np.ascontiguousarray(a,dtype='<c16').tobytes()).hexdigest()


def run(tag,plan=False):
    import scipy
    WORK.mkdir(parents=True,exist_ok=True)
    mesh,spec,opts,g,az,el = case(tag)
    common = dict(tag=tag,ghz=g,inputs=spec,options=opts,threads=opts['threads'],
                  system=sys.platform,cpu=processor(),numpy=np.__version__,scipy=scipy.__version__,
                  looks=len(az)*len(el),python=sys.version.split()[0],
                  geometry=sha256((mesh[0] if isinstance(mesh,tuple) else mesh).tobytes()).hexdigest())
    if tag in REFERENCED:
        truth,n,digest = reference(*REFERENCED[tag])
        common.update(reference_dof=n,reference_sha256=digest)
    load = sample()
    begin,cpu = perf_counter(),process_time()
    try:
        x = solve(mesh,[g],az,el,options=opts,plan=plan,**spec)
    except (ValueError,MemoryError,ArithmeticError,RuntimeError,OSError) as exc:
        common.update(case='refused',reason=str(exc))
    else:
        common.update(case='plan' if plan else 'solved',details=x[0] if plan else x.diagnostics[0])
    common.update(seconds=perf_counter()-begin,process_s=process_time()-cpu,peak_MiB=peak_mib(),
                  guest=interval(load,sample()))
    if common['case']=='solved':
        f = archive_order(x.field)
        if not np.isfinite(f).all():
            raise ArithmeticError('Nonfinite fields')
        common['sha256'] = grid_digest(f)
        x.save(WORK/(tag+'.grim'))
        np.save(WORK/(tag+'.npy'),f)
        if tag in REFERENCED:
            common['complex_peak'] = float(abs(f[:,:2]-truth).max()/abs(truth).max())
    print(json.dumps(common,allow_nan=False),flush=True)


if __name__=='__main__':
    if sys.argv[1]=='fetch':
        fetch()
    else:
        run(sys.argv[1],sys.argv[2:]==['plan'])
