"""One-bounce planar aperture with a PEC backing. No repo writes or source edits."""
import csv, tempfile, inspect, textwrap, time
from pathlib import Path
from unittest.mock import patch
from stack_reference import *
from GRIM_Backend.po.calculation import mesh_estimate as m, coated_skin as cs
from ghost_backend.execution import options
options.fresh_cpu_budget=lambda **kw:1

def plate(d,twosided=False):
    corners=np.array([[-X,-Y,0],[X,-Y,0],[X,Y,0],[-X,Y,0]])*.5
    tri=corners[[[0,1,2],[0,2,3]]]
    if twosided: tri=np.concatenate([tri,tri[:,::-1]])
    p=d/'calibration.stl'
    p.write_text('solid test\n'+''.join('facet normal 0 0 0\nouter loop\n'+''.join(
        'vertex %.17g %.17g %.17g\n'%tuple(v) for v in t)+'endloop\nendfacet\n' for t in tri)+'endsolid test\n')
    return p

def material(d,freqs,z):
    c=d/'calibration.csv'
    c.write_text('frequency_hz,resistance_ohm,reactance_ohm\n'+''.join(
        '%.17g,%.17g,%.17g\n'%(v*1.e9,ETA*w.real,ETA*w.imag) for v,w in zip(freqs,z)))
    return c

def run(d,p,c,a=A,e=E,f=F,b=1):
    q=d/'test.grim'
    info=m.estimate_body_from_mesh(p,units='meters',output_grim=q,frequencies_ghz=f,
        azimuths_deg=a,elevations_deg=e,bounces=b,coating=c)
    with np.load(q) as saved:
        return saved['rcs_complex'],info['sharp_edge_count']

def prototype(layers):
    def response(skin,k,u,sv,sh):
        # Separate characteristic impedances by polarization. Input from PEC outward.
        assert (skin==1).all()
        r=[]
        for tm in (True,False):
            z=0.
            for eps,mu,depth in reversed(layers):
                w=np.sqrt(eps*mu-1.+u*u)
                zc=w/eps if tm else mu/w
                prop=1j*np.tan(k*depth*w)
                z=zc*(z+zc*prop)/(zc+z*prop)
            zair=u if tm else 1/u
            r.append((zair-z)/(zair+z))
        d=r[1]-r[0]
        return r[0]+d*sv**2,r[0]+d*sh**2,d*sv*sh
    src=textwrap.dedent(inspect.getsource(m.MeshBody._some))
    old='coated_skin.facet_return(impedance[skin, column], cosine, *sides)'
    assert src.count(old)==1
    ns=dict(vars(m),_stack_response=response)
    exec(src.replace(old,'_stack_response(skin, wavenumber, cosine, *sides)'),ns)
    return patch.object(m.MeshBody,'_some',ns['_some'])

def fields(d,p,layers):
    r,l,residual=ref(layers)
    Z=[scalar(layers,float(f)) for f in F]
    c=material(d,F,Z)
    print('CSV range',min(map(abs,Z)),max(map(abs,Z)))
    b,n=run(d,p,c)
    assert n==0
    with prototype(layers):
        x,n=run(d,p,c)
    assert n==0
    print('reference change',residual,'baseline local max m',abs(b[...,:2]-l).max(),
        'patched max m',abs(x[...,:2]-r).max(),'max VH m',max(abs(b[...,2]).max(),abs(x[...,2]).max()))
    assert abs(b[...,:2]-l).max()<1e-11 and abs(x[...,:2]-r).max()<1e-11
    return b[...,:2],x[...,:2],r,l,residual

def rows(name,r,b,x):
    for i,j,h,p in np.ndindex(r.shape):
        t=i,j,h,p
        row=[name,A[i],E[j],F[h],['VV','HH'][p],db(r[t]),db(r).max()-db(r[t])]
        for a in [b,x]:
            error=db(a[t])-db(r[t])
            row.extend([db(a[t]),db(a).max()-db(a[t]),error,int(abs(error)>3),
                abs(a[t]-r[t]),np.angle(a[t]*np.conjugate(r[t]),deg=True)])
        yield row

def summarize(name,r,b,x):
    d=db(b)-db(r)
    for p in [0,1]:
        val=d[0,:,:,p]
        j,h=np.unravel_index(abs(val).argmax(),val.shape)
        t=0,j,h,p
        yield [name,['VV','HH'][p],np.sum(abs(val)>3),np.sum(abs(d[:,:,:,p])>3),
            np.sum((abs(val)>3)&(db(r).max()-db(r[0,:,:,p])<30)),E[j],F[h],db(r[t]),db(r).max()-db(r[t]),
            db(b[t]),d[t],abs(db(x)-db(r)).max(),abs(x-r).max()]

def main():
    with tempfile.TemporaryDirectory() as folder, open('plates.csv','w') as out,open('plate_summary.csv','w') as q:
        d=Path(folder);p=plate(d)
        w=csv.writer(out);s=csv.writer(q)
        w.writerow(('name az el GHz pol reference_dBsm ref_depth_dB '
             'csv_dBsm csv_depth_dB csv_error_dB csv_over3 csv_complex_m csv_phase_deg '
             'stack_dBsm stack_depth_dB stack_error_dB stack_over3 stack_complex_m stack_phase_deg').split())
        s.writerow(('name pol over3_of80_az0 over3_of240_allaz over3_of80_depth_lt30 worst_el_az0 worst_GHz_az0 '
             'reference ref_depth csv csv_error stack_max_dB stack_max_complex_m').split())
        data={}
        for name,layers in STACKS.items():
            print(name,flush=True)
            b,x,r,l,u=fields(d,p,layers)
            w.writerows(rows(name,r,b,x))
            s.writerows(summarize(name,r,b,x))
            data[name]=[b,x,r,l]
        a=data['twin_a'];v=data['twin_b']
        assert np.array_equal(a[0],v[0])
        print('twin CSV difference m',abs(a[0]-v[0]).max())
        q=db(a[2])-db(v[2])
        i,j,h,k=np.unravel_index(abs(q).argmax(),q.shape)
        print('largest twin difference',q[i,j,h,k],A[i],E[j],F[h],k)
        # Table refinement test on the same two-layer case. Compare local scalar PO with exact normal rows.
        stack=STACKS['double'];b,x,r,l=data['double']
        interp={}
        for num in [4,9,17,33,65,129,257]:
            f=np.linspace(1,10,num)
            z=np.array([scalar(stack,float(h)) for h in f])
            y,n=run(d,p,material(d,f,z))
            y=y[:,:,:,:2]
            dev=db(y)-db(b)
            print('frequency knots',num,'max dB change',abs(dev).max(),'misses',np.sum(abs(dev)>3))
            interp[num]=y
        for num,y in interp.items():
            w.writerows(rows('interp_'+str(num),b,y,interp[257]))
            s.writerows(summarize('interp_'+str(num),b,y,interp[257]))

if __name__=='__main__':main()
