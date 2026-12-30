"""Check the mean triangle integral against independent high-precision divided differences."""
from pathlib import Path
import csv, os, sys, hashlib, json
import numpy as np
import mpmath as mp
HERE=Path(__file__).resolve().parent
ROOT=Path(os.environ['GRIM_ROOT']).resolve()
sys.path[:0]=[str(ROOT),str(ROOT/'tools/GHOST')]
from GRIM_Backend.po.calculation import mesh_estimate as m
assert m.native_phase.available() and Path(m.__file__).is_relative_to(ROOT)

def exact(p):
    a,b,c=sorted(map(mp.mpf,map(float,p)))
    e=lambda x:mp.exp(1j*x)
    if a==c:
        return e(a)
    if a==b or b==c:
        if b==c:a,c=c,a
        d=1j*(c-a)
        return 2*e(a)*(mp.expm1(d)-d)/d**2
    return -2*(e(a)/((a-b)*(a-c))+e(b)/((b-a)*(b-c))+e(c)/((c-a)*(c-b)))

def stress():
    rng=np.random.default_rng(601)
    for category in ['flat','equal','ordinary','cutoff_low','cutoff_high','far','large_offset','near_zero']:
        for _ in range(192):
            base=rng.uniform(-440,440)
            delta=rng.uniform(-30,30)
            if category=='flat': p=np.full(3,base)
            if category=='equal': p=np.array([base,base,base+delta])
            if category=='ordinary': p=rng.uniform(-440,440,3)
            if category.startswith('cutoff'):
                d=.001+(-1 if category.endswith('low') else 1)*1e-10
                p=base+np.array([0,rng.uniform(0,d),d])
            if category=='far':p=1e6+rng.uniform(-800,800,3)
            if category=='large_offset':p=333333.333+rng.uniform(-10.,10.,3)
            if category=='near_zero':p=base+2*np.pi*np.array([0.,1.,2.])+rng.normal(0,1e-7,3)
            yield category,rng.permutation(p)

def mixed():
    rng=np.random.default_rng(640)
    rows=[]
    for n in [0,1,127,128,129,257,2049]:
        xyz=rng.uniform(-2.,2.,(3,n))
        k=2*np.pi/.299792458*rng.permutation(np.linspace(1.,10.,19))
        order=np.argsort(k)
        first,last=np.sort(rng.integers(0,len(k)+1,size=(2,n)),axis=0)
        for own in [1,len(k)]:
            shape=(n,own,2,2)
            w=rng.normal(size=shape)+1j*rng.normal(size=shape)
            for mask in [False,True]:
                a=m.native_phase.sums(xyz,k,w,order,first if mask else None,last if mask else None)
                b=np.zeros_like(a)
                for i,j in enumerate(order):
                    keep=((first<=i)&(i<last)) if mask else np.ones(n,bool)
                    phases=m._phase_integral(*(xyz[:,keep]*k[j]))
                    b[j]=np.einsum('n,nab->ab',phases,w[keep,j if own>1 else 0])
                rows.append([n,own,mask,abs(a-b).max(),np.linalg.norm(a-b)])
    with (HERE/'blocks.csv').open('w') as f:
        writer=csv.writer(f,lineterminator='\n')
        writer.writerow('triangles weight_columns masked max_abs l2'.split())
        writer.writerows(rows)
    # A real two-million-pair crossing. The callback must be observed on the second chunk.
    n=4001
    k=np.arange(501,dtype=float)
    calls=[]
    def stop():
        calls.append(1)
        return len(calls)==2
    try:
        m.native_phase.sums(np.zeros((3,n)),k,np.ones((n,1)),cancel_check=stop)
        raise AssertionError('missed stop')
    except InterruptedError:
        assert len(calls)==2
    print('stop observed at callback',len(calls))

def run():
    # Match both shipped files and the source to their release manifests.
    root=ROOT/'tools/GHOST'
    for manifest in ('NATIVE_LIBRARIES.json','NATIVE_LIBRARIES_LINUX.json'):
        entry,=[item for item in json.loads((root/manifest).read_text())['libraries']
                if 'ghost_phase.' in item['path']]
        for item,checksum in [('source','source_sha256'),('path','sha256')]:
            assert hashlib.sha256((root/entry[item]).read_bytes()).hexdigest()==entry[checksum]
    rows=[]
    for category,p in stress():
        a=m.native_phase.sums(p[:,None],np.ones(1),np.ones((1,1)))[0]
        b=m._phase_integral(*(p[:,None]))[0]
        with mp.workdps(70):e=complex(exact(p))
        with mp.workdps(100):x=complex(exact(p))
        rows.append([category,*p,x.real,x.imag,a.real,a.imag,b.real,b.imag,abs(a-x),abs(b-x),abs(a-b),abs(e-x)])
    with (HERE/'phase.csv').open('w') as f:
        writer=csv.writer(f,lineterminator='\n')
        writer.writerow('category p0 p1 p2 ref_re ref_im C_re C_im numpy_re numpy_im C_abs numpy_abs delta_abs repeat_abs'.split())
        writer.writerows(rows)
    mixed()
if __name__=='__main__':run()
