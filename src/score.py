"""Score per-cut and per-channel, independently of task scheduling and Windows code."""
from pathlib import Path
import numpy as np
import json,csv,math
from scenes import spec
ABS=1.e-4*math.sin(math.radians(1e-5))

def scores(test,ref,global_peak=False):
    assert ref.shape==test.shape and ref.ndim==3 and ref.shape[-1]==2
    if not np.isfinite(test).all() or not np.isfinite(ref).all():raise ValueError('nonfinite')
    peak=abs(ref).max(axis=(0,1) if global_peak else 1,keepdims=True)
    if np.any(peak<=0):raise ValueError('zero reference channel')
    level=abs(ref)/peak
    err=abs(test-ref)/peak
    w=level>=1.e-4
    if np.any(test[w]==0): raise ValueError('zero candidate at finite reference')
    ratio=test[w]/ref[w]
    db=abs(20*np.log10(abs(ratio)))
    ph=abs(np.angle(ratio,deg=True))
    return dict(points=ref.size,faint=int((level<1e-3).sum()),dark=int((~w).sum()),min_strength=float(level.min()),
       field=float(err.max()),field_miss=int((err>1e-10).sum()),floor=float(err[~w].max(initial=0.)),
       floor_miss=int((err[~w]>ABS).sum()),db=float(db.max()),phase=float(ph.max()),db_miss=int((db>1e-5).sum()),
       phase_miss=int((ph>1e-5).sum()),boundary=int(((level>9.8e-5)&(level<1.02e-4)).sum()),
       conservative=float((err/np.maximum(level,1e-4)).max()),conservative_miss=int((err/np.maximum(level,1e-4)>ABS*1e4).sum()))

def physics(a,inc,obs):
    peak=abs(a).max(axis=(0,1))
    # Check reciprocity at every incident direction and its transpose.
    ii=np.searchsorted(obs,inc)
    assert np.array_equal(obs[ii],inc)
    square=a[:,ii]
    reciprocity=float(np.max(abs(square-square.transpose(1,0,2))/peak))
    # Use all 360 integer directions for the integrated width. Forward scatter
    # is incidence + 180 degrees. Use a full 360-term DFT for off-grid directions.
    u=a[:,np.searchsorted(obs,np.arange(360))]
    waves=np.exp(1j*np.outer(np.deg2rad(inc+180),np.fft.fftfreq(360)*360))
    f=np.einsum('jk,jkp->jp',waves,np.fft.fft(u,axis=1)/360)
    assert np.min(f.imag)>0
    ratio=(abs(u)**2).mean(axis=1)/(4*f.imag)
    return dict(reciprocity=reciprocity,energy_low=float(ratio.min()),energy_high=float(ratio.max()))

def analytic(name,inc,obs,N):
    from scipy.special import jv,jvp,hankel2,h2vp
    x=spec[name][1]*1.e9*2*np.pi*.14/299792458.
    e=3.4-.08j
    m=np.sqrt(e);n=np.arange(N)
    # Impose continuity of field and scaled normal flux at the radius.
    # J(x) + a H2(x) = b J(mx); J'(x) + a H2'(x) = b m J'(mx) / beta.
    cos=np.cos(np.deg2rad(obs[None,:,None]-inc[:,None,None]+180)*n)
    out=[]
    for beta in (e,1):
        u=jv(n,m*x);v=m*jvp(n,m*x)/beta
        t=(jv(n,x)*v-jvp(n,x)*u)/(h2vp(n,x)*u-hankel2(n,x)*v)
        out.append(cos@(-4j*t*np.where(n==0,1.,2.)))
    return np.stack(out,axis=-1)

def load(key):
    with np.load('raw/'+key+'.npz',allow_pickle=False) as d:
        inc,obs,f,s=(d[i] for i in ('inc','obs','fields','spectral'))
    rec=json.load(open('raw/'+key+'.json'))
    import hashlib
    assert hashlib.sha256(f.tobytes()).hexdigest()==rec['digest'] and f.shape==(len(inc),len(obs),2)
    return inc,obs,f,s,rec

def scaled(t,v):return float(np.max(abs(t-v)/abs(v).max(axis=1,keepdims=True)))
def collect(names):
    cases=[];zeros=[];mesh=[]
    for name in names:
        i,o,a,s,ref=load(name+'-dense')
        roots=json.load(open('raw/'+name+'-points.json'))['roots']
        n=spec[name][0]
        analytic_ref=None
        if name.startswith('circle'):
            analytic_ref=analytic(name,i,o,40)
            assert scaled(analytic(name,i,o,32),analytic_ref)<1e-13
        coarse=[]
        for f in (4,2,1):
            k=name+('-'+str(n//f) if f!=1 else '')+'-dense'
            u,v,b,t,r=load(k)
            assert np.array_equal(i,u) and np.array_equal(o,v)
            mesh.append(dict(case=name,n=n//f,unknowns=r['unknowns'],gate=r['gate'],condition=r['cond'],
                     change=scaled(coarse[-1],b) if coarse else '',analytic=scaled(b,analytic_ref) if analytic_ref is not None else '',
                     spectral=scaled(t,b),**physics(b,i,o)))
            coarse.append(b)
        for mode in ('dense','standard','weighted'):
            u,v,b,t,r=load(name+'-'+mode)
            assert np.array_equal(i,u) and np.array_equal(o,v)
            checks=[x for x in ref['checks'] if x['method']==mode]
            stats={}
            if mode!='dense':
                assert len(checks)==2 and all(len(x['total']['physical'])==len(i) for x in checks)
            for metric in ('physical','equilibrated'):
                for component in ('total','retained','operator'):
                    stats[metric+'_'+component]=max((max(x[component][metric]) for x in checks),default='')
            for variant,h in [('direct',b),('spectral',t)]:
                if mode=='dense' and variant=='direct':continue
                cases.append(dict(case=name,method=mode,variant=variant,gate=r['gate'],unknowns=r['unknowns'],cond=r['cond'],
                     **stats,**scores(h,a),global_field=scores(h,a,True)['field'],projection_only=scaled(h,b),**physics(h,i,o)))
            for z in roots:
                p=z['pol'];ix=np.searchsorted(i,z['inc']);j=np.searchsorted(o,z['obs'])
                assert i[ix]==z['inc'] and o[j]==z['obs']
                peak=abs(a[ix,:,p]).max()
                c=(ix,j,p);level=abs(a[ix,:,p])/peak
                around=(level<1e-4)&(abs(o-z['obs'])<1.0)
                zeros.append(dict(case=name,pol=['VV','HH'][p],method=mode,inc=i[ix],obs=o[j],left=int(around[:j].sum()),
                    right=int(around[j+1:].sum()),dense=level[j],test=abs(b[c])/peak,candidate=abs(t[c])/peak,
                    compression=abs(b[c]-a[c])/peak,synthesis=abs(t[c]-b[c])/peak,
                    mesh_move=abs(coarse[1][c]-a[c])/peak,analytic=abs(analytic_ref[c])/peak if analytic_ref is not None else ''))
    return {'accuracy':cases,'zeros':zeros,'mesh':mesh}

def write(name,rows):
    with open(name+'.csv','x') as f:
        w=csv.DictWriter(f,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)
if __name__=='__main__':
    for name,rows in collect(spec).items():write(name,rows)
