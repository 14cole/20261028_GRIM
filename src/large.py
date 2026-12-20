"""One local, pre-inspected solve. Use audit (file captures) OR time (no hooks)."""
from pathlib import Path
import hashlib,os,sys,json
from types import SimpleNamespace
import numpy as np
if sys.platform=='win32':
    # The pinned Linux fixture imports resource only to read process peak RSS.
    import ctypes as ct
    from ctypes import wintypes as wt
    class Info(ct.Structure):
        _fields_=[('cb',wt.DWORD),('faults',wt.DWORD)]+[(k,ct.c_size_t) for k in
            'peak ws pp p npp np file peakFile'.split()]
    def usage(_):
        data=Info()
        data.cb=ct.sizeof(data)
        mem=ct.WinDLL('psapi',use_last_error=True).GetProcessMemoryInfo
        mem.argtypes=(wt.HANDLE,ct.POINTER(Info),wt.DWORD)
        mem.restype=wt.BOOL
        if not mem(wt.HANDLE(-1),ct.byref(data),data.cb):raise ct.WinError(ct.get_last_error())
        return SimpleNamespace(ru_maxrss=data.peak/1024)
    sys.modules['resource']=SimpleNamespace(RUSAGE_SELF=0,getrusage=usage)
import model,mono_test
from mono import mono
from scenes import spec
from ghost_backend.twod import operators
sizes=dict(metal=4096,pair=1024,magnet=2560)
def run(case,arm,method,workers,mode):
    n=sizes[case]
    _,f,p=spec[case]
    spec[case]=n,f,p
    assert arm in ('base','fast') and method in ('dense','standard')
    path=Path(operators.__file__).resolve()
    assert Path(os.environ['G']).resolve() in path.parents
    digest=hashlib.sha256(path.read_bytes().replace(b'\r\n',b'\n')).hexdigest()
    expected=dict(base='d2b0f4726a1211b556163341ddf79bb1fccef5e70296063ab67ff5091ca649d3',
        fast='5e81d19087426d6f552fa869d0ae5ce75453942a916048d65681ca979a1dd966')
    assert digest==expected[arm],digest
    if mode=='audit':
        mono_test.run(case,arm,method,workers)
        return
    assert method=='standard' and mode.isdecimal()
    a,r=mono(case,n,f,np.arange(361.),method,'auto',int(workers))
    assert r['gate'] and r['backend']=='cpu_hmatrix',r['backend']
    r.update(arm=arm,rep=int(mode),ops_digest=digest)
    with open(f'time/{case}-{arm}-{workers}-{mode}.json','x') as fp:json.dump(r,fp,allow_nan=False)
    print(case,arm,mode,round(r['seconds'],2),round(r['rss'],1),flush=True)
if __name__=='__main__':run(*sys.argv[1:])
