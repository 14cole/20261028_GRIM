"""Austin IVA closed model. Verify the mesh independently before invoking GRIM."""
import os
for key in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):
    os.environ[key] = '1'
from pathlib import Path
import sys
import tempfile
import time
from zipfile import ZipFile

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE.parent/'R5'), str(ROOT), str(ROOT/'tools/GHOST')]
from sources import BASE, FILES, fetch, quote, sha256

L = 9.1875 * .0254
AZ = np.arange(361)/2
FREQ = [2.58, 5.12, 7., 10.25]
DIGEST = {'AA':'ed213a655c7ed355b3100aced2256b4da5cbc56720c59119463d00a54f0adedc',
          'AB':'4ef8974ae8184a6275aa2f35b5eac11e9523310943a02358fa404e0d5ebd567a'}


def load_sources():
    fetch(BASE+'LICENSE.txt','LICENSE.txt',
          'cbb390802ec61bf070d1bbfbdcd9051fbd842d9635739cd87b07a1d7b03036af')
    original = (HERE.parent/'R5'/'AUSTIN_LICENSE.txt').read_text().split()
    assert Path('LICENSE.txt').read_text().split() == original
    folder,digest = FILES['IVA']
    fetch(BASE+quote(folder+'/IVA-Reference Data.zip'),'IVA.zip',digest)
    for tag,digest in DIGEST.items():
        p = 'Problem IV-PRIME Aircrafts/INP_Meshes/Closed-Duct_PRIME_model_mesh'
        fetch(BASE+quote(p+tag+'.zip'),tag+'.zip',digest)


def plane(tag):
    p = Path(tag+'.zip')
    assert sha256(p.read_bytes()).hexdigest() == DIGEST[tag]
    with ZipFile(p) as z:
        with z.open('Closed-Duct_PRIME_model_mesh'+tag+'.inp') as f:
            nv,nt = map(int, f.readline().split())
            v = np.loadtxt(f,max_rows=nv)
            t = np.loadtxt(f,dtype=int)-1
    assert (nt,nv)=={'AA':(10404,5204),'AB':(20360,10182)}[tag]
    assert t.shape==(nt,3) and v.shape==(nv,3)
    assert t.min()==0 and t.max()==nv-1
    # The published half meshes have opposite windings.
    mask = v[t][:,:,1].mean(axis=1)>0
    assert 2*mask.sum()==len(t)
    t[mask] = t[mask,::-1]
    e = np.stack([t,np.roll(t,1,axis=1)],axis=-1).reshape(-1,2)
    assert len(np.unique(e,axis=0)) == len(e)
    assert np.all(np.unique(np.sort(e,axis=1),axis=0,return_counts=True)[1]==2)
    assert nv-3*nt//2+nt == 2
    # In the input, maximum z is on the tail at high x. Rotate 180 degrees about z.
    length = np.ptp(v[:,0])
    assert abs(length - 592.763*.0254) < 1e-4
    assert v[v[:,2].argmax(),0] > .9*length
    assert np.ptp(v[v[:,0]<.05*length,1]) < .05*length
    v = (v-v.mean(axis=0))*np.array([-1,-1,1])*(L/length)
    assert np.linalg.det(v[t]).sum() > 0
    print(tag,nt,np.ptp(v,axis=0),np.linalg.det(v[t]).sum()/6,flush=True)
    return v[t]


def run(tag):
    from GRIM_Backend.po.calculation import mesh_estimate as m
    from ghost_backend.execution import options
    options.fresh_cpu_budget = lambda **kw: 1
    t = plane(tag)
    p = Path(tag+'.stl')
    with p.open('w') as o:
        print('solid closed',file=o)
        for tri in t:
            print('facet normal 0 0 0\nouter loop',file=o)
            for v in tri:
                print('vertex %.17g %.17g %.17g' % tuple(v),file=o)
            print('endloop\nendfacet',file=o)
        print('endsolid closed',file=o)
    kwargs = dict(units='meters',output_grim=Path(tag+'.grim'),frequencies_ghz=FREQ,
                  azimuths_deg=AZ,elevations_deg=[0.])
    try:
        m.estimate_body_from_mesh(p, **kwargs, round_body=True)
    except ValueError as exc:
        if 'GHOST solves a round body, and this mesh has none' not in str(exc):
            raise
        print(exc,flush=True)
    else:
        raise RuntimeError('Unexpected round-body detection')
    start = time.perf_counter()
    info = m.estimate_body_from_mesh(p, **kwargs)
    assert info['triangle_count']==len(t)
    print(time.perf_counter()-start,info['sharp_edge_count'],info['warnings'],flush=True)
    with np.load(info['output']) as z:
        x = z['rcs_complex'][:,0,:,:2]
    assert x.shape==(len(AZ),len(FREQ),2)
    y = 10*np.log10(4*np.pi*abs(x)**2)
    assert np.isfinite(y).all()
    np.save(tag+'.npy',y)


def process():
    import report
    rows, totals = [], []
    archives = {}
    assert sha256(Path('IVA.zip').read_bytes()).hexdigest()==FILES['IVA'][1]
    with ZipFile('IVA.zip') as z:
        for name in z.namelist():
            if not name.endswith('.txt'):
                continue
            raw = np.loadtxt(z.open(name))
            f = float(raw[0,0]/1e9)
            pol = name.split('.')[-2]*2
            kind = name.split('_')[0]
            n = 361 if kind=='ref' else 721
            assert raw.shape==(n,4) and np.isfinite(raw).all()
            assert np.all(raw[:,0]==raw[0,0]) and np.all(raw[:,1]==90)
            np.testing.assert_array_equal(raw[:,2],np.linspace(0.,180.,n))
            assert (f,pol,kind) not in archives
            archives[f,pol,kind] = raw[::(n-1)//360,3]
    assert len(archives)==22
    aa,ab = (np.load(t+'.npy') for t in DIGEST)
    for j,f in enumerate(FREQ):
        data = {}
        for k,p in enumerate(report.POLS):
            d = dict(m1=archives[f,p,'meas.m1'],archie=archives[f,p,'ref'],
                     po_AA=aa[:,j,k],po=ab[:,j,k])
            if f!=2.58:
                d['m2'] = archives[f,p,'meas.m2']
            data[p]=d
            h = d['m1'].max()-d['m1']
            z = {key:values-d['m1'] for key,values in d.items() if key!='m1'}
            for i,a in enumerate(AZ):
                row = dict(GHz=f,az_deg=a,el_deg=0,pol=p,depth=h[i],
                           m1=d['m1'][i],m2=d['m2'][i] if 'm2' in d else '',
                           archie=d['archie'][i],po_AA=d['po_AA'][i],po_AB=d['po'][i],
                           abs_movement=abs(d['po'][i]-d['po_AA'][i]),
                           diff_po_AA=z['po_AA'][i],diff_po_AB=z['po'][i],
                           diff_archie=z['archie'][i],diff_m2=z['m2'][i] if 'm2' in z else '')
                rows.append(row)
            for key,delta in z.items():
                for lo,hi in [(0,np.inf)]+list(zip(report.DEPTH,report.DEPTH[1:])):
                    x = abs(delta[(h>=lo)&(h<hi)])
                    if len(x)==0:
                        continue
                    totals.append(dict(GHz=f,pol=p,method='po_AB' if key=='po' else key,
                                       depth_min=lo,depth_max=hi,n=len(x),
                                       over3=(x>3).sum(),median_abs_dB=np.median(x),
                                       p95_abs_dB=np.quantile(x,.95)))
        report.plots(f,data,title='Austin IVA   /   Closed PRIME model',out=HERE)
    report.save(HERE/'levels.csv',rows)
    report.save(HERE/'depth.csv',totals)


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as work:
        os.chdir(work)
        load_sources()
        for mesh in DIGEST:
            run(mesh)
        process()
