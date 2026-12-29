"""Holdout geometry. Same stack oblique to the VV/HH radar basis, with nonzero VH."""
from plates import *

az=np.arange(0.,360.,45.)
el=[35.,50.,65.,80.]
a0,t=np.radians([17.,30.])
u=np.array([np.cos(t)*np.cos(a0),np.cos(t)*np.sin(a0),-np.sin(t)])
v=np.array([-np.sin(a0),np.cos(a0),0.])
normal=np.cross(u,v)
stack=STACKS['double']

def rotated(d):
    p=plate(d)
    def edit(s):
        if not s.startswith('vertex'):return s
        x,y,_=map(float,s.split()[1:])
        return 'vertex %.17g %.17g %.17g'%tuple(x*u+y*v)
    p.write_text('\n'.join(edit(s) for s in p.read_text().splitlines())+'\n')
    return p

def reference():
    r=np.empty((len(az),len(el),len(F),3),complex);local=np.empty_like(r)
    residual=0.
    Z=[scalar(stack,float(f)) for f in F]
    for i,a in enumerate(np.radians(az)):
        for j,e in enumerate(np.radians(el)):
            d=np.array([np.cos(a)*np.cos(e),np.sin(a)*np.cos(e),np.sin(e)])
            h=np.array([-np.sin(a),np.cos(a),0.])
            basis=np.stack([np.cross(h,d),h])
            cross=np.cross(d,normal)
            s=cross/np.linalg.norm(cross)
            b=np.stack([np.cross(d,s),s])@basis.T
            c=d@normal
            assert 0<c<1
            for k,f in enumerate(F):
                wave=2*np.pi*f/.299792458
                aperture=(-1j*wave/(2*np.pi)*X*Y*c
                    *np.sinc(wave*X*(d@u)/np.pi)*np.sinc(wave*Y*(d@v)/np.pi))
                co=[]
                for p in ['VV','HH']:
                    z1,z2=[plane(stack,float(f),float(np.degrees(np.arcsin(c))),p,dps) for dps in [35,70]]
                    with mp.workdps(80):residual=max(residual,float(abs(z2-z1)))
                    co.append(complex(z2))
                z=Z[k]
                simplified=[(c-z)/(c+z),(1-z*c)/(1+z*c)]
                for data,vals in [(r,co),(local,simplified)]:
                    J=aperture*(b.T@np.diag(vals)@b)
                    data[i,j,k]=[J[0,0],J[1,1],J[0,1]]
    return r,local,residual

if __name__=='__main__':
    with tempfile.TemporaryDirectory() as folder:
        d=Path(folder)
        p=rotated(d)
        c=material(d,F,[scalar(stack,float(f)) for f in F])
        y,n=run(d,p,c,a=az,e=el)
        assert n==0
        with prototype(stack):
            x,n=run(d,p,c,a=az,e=el)
        r,l,residual=reference()
        print('ref 35 to 70 digit change',residual)
        print('old vs local m',abs(y-l).max(),'new vs stack m',abs(x-r).max())
        assert abs(y-l).max()<1e-11 and abs(x-r).max()<1e-11
        print('new max dB',abs(db(x)-db(r)).max())
        print('old >3',np.sum(abs(db(y)-db(r))>3,axis=(0,1,2)))
        with open('tilt.csv','w') as out:
            w=csv.writer(out)
            w.writerow(('az el GHz pol reference_dBsm ref_depth_dB csv_dBsm csv_depth_dB '
                'csv_error_dB csv_over3 csv_complex_m csv_phase_deg stack_dBsm stack_depth_dB '
                'stack_error_dB stack_over3 stack_complex_m stack_phase_deg').split())
            for i,j,h,k in np.ndindex(r.shape):
                sel=i,j,h,k
                row=[az[i],el[j],F[h],['VV','HH','VH'][k],db(r[sel]),db(r).max()-db(r[sel])]
                for data in (y,x):
                    delta=db(data[sel])-db(r[sel])
                    row.extend([db(data[sel]),db(data).max()-db(data[sel]),delta,int(abs(delta)>3),
                        abs(data[sel]-r[sel]),np.angle(data[sel]*np.conj(r[sel]),deg=True)])
                w.writerow(row)
