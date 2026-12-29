"""Study the local slant model using GHOST's on-grid complex sampler."""
import csv
from reference import *
from ghost_backend.assembly.line_expansion import SeamCoefficients, ELECTRIC_LINE

def evaluate(kind,dimension,material,N,oblique,t):
    er,mr=LAYERS[material]
    k=K if oblique else K*np.cos(np.deg2rad(t))
    t=t if oblique else 0.
    if kind=='groove':
        return groove(k,t,er,mr,width=dimension,N=N)
    s=cylinder(k,t,er,mr,h=dimension,N=N)
    if kind=='difference':
        s-=cylinder(k,t,1,1,bare=True,N=N)
    return np.tile(s,(3,1,1))

def db(z):
    return 20*np.log10(abs(z))

def sample(s):
    # Convert phase convention and far-field normalization to electric-line at broadside.
    # A* equals (-i/2) times S at positive-time convention, since the
    # axial integral of the 3D outgoing Green function is -i H0(2)/4.
    table=2j*np.conj(s[::-1].diagonal(axis1=-2,axis2=-1))
    c=np.cos(np.deg2rad(TILT))
    obj=SeamCoefficients(10.,PHI,table[-1,:,0],table[-1,:,1],convention=ELECTRIC_LINE,
        slant_frequencies_ghz=10*c[::-1],slant_tm=table[:,:,0],slant_te=table[:,:,1])
    angles,tilts=np.meshgrid(PHI,c)
    approx=np.stack(obj.sample(angles,tilts),axis=-1)
    assert np.allclose(approx,table[::-1],atol=1.e-14,rtol=1.e-14)
    return np.conj(approx/(2j))

def case(kind,dimension,material):
    orders=(40,80,160) if kind=='groove' else (12,20,32)
    exact,app=[np.array([[evaluate(kind,dimension,material,N,oblique,t)
                         for t in TILT] for N in orders]) for oblique in (True,False)]
    e=exact.diagonal(axis1=-2,axis2=-1)
    a=app.diagonal(axis1=-2,axis2=-1)
    approx=sample(app[-1])
    assert np.max(abs(approx[0]-e[-1,0]))<1.e-10
    assert np.max(abs(exact[...,0,1]+exact[...,1,0]))<1.e-10
    peak=np.max(abs(e[-1]),axis=(0,1))
    rows=[]
    for i,t in enumerate(TILT):
        for j,phi in enumerate(PHI if kind=='groove' else [90.]):
            for z,pol in enumerate(['TM','TE']):
                r=e[:,i,j,z]
                g=a[:,i,j,z]
                v=approx[i,j,z]
                ref=r[-1]
                err=db(v/ref)
                fine=max(abs(db(r[2]/r[1])),abs(db(g[2]/g[1])))
                coarse=max(abs(db(r[1]/r[0])),abs(db(g[1]/g[0])))
                x=exact[-1,i,j,z,1-z]
                rows.append(dict(kind=kind,material=material,size_mm=dimension,tilt_deg=t,phi_deg=phi,
                    pol=pol,exact_re=ref.real,exact_im=ref.imag,estimated_re=v.real,estimated_im=v.imag,
                    exact_db=db(ref),estimated_db=db(v),error_db=err,relative_db=db(ref/peak[z]),
                    field_error_pct=100*abs(v-ref)/peak[z],peak=peak[z],cross_re=x.real,cross_im=x.imag,
                    cross_pct=100*abs(x)/max(peak),coarse_db=coarse,fine_db=fine))
    return rows

def main():
    allrows=[]
    for kind in ['cylinder','difference','groove']:
        for dimension in WIDTH if kind=='groove' else THICKNESS:
            for material in LAYERS:
                rows=case(kind,dimension,material)
                print(kind,dimension,material,'coarse/fine',max(r['coarse_db'] for r in rows),max(r['fine_db'] for r in rows))
                allrows.extend(rows)
    with open('measurements.csv','w') as out:
        writer=csv.DictWriter(out,fieldnames=list(allrows[0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(allrows)
    for kind in ['cylinder','difference','groove']:
        sel=[r for r in allrows if r['kind']==kind]
        print(kind,'over 3 dB',sum(abs(r['error_db'])>3 for r in sel),'of',len(sel))
        print('worst cross',max(sel,key=lambda r:r['cross_pct']))
        for pol in ['TM','TE']:
            p=[r for r in sel if r['pol']==pol]
            worst=max(p,key=lambda r:abs(r['error_db']))
            print('worst',worst)
            print('max by angle',[(t,round(max(abs(r['error_db']) for r in p if r['tilt_deg']==t),2)) for t in TILT])
    print('Max coarse/fine',max(r['coarse_db'] for r in allrows),max(r['fine_db'] for r in allrows))
    print('Failed refinement',sum(r['fine_db']>=.1 for r in allrows))

if __name__=='__main__':
    main()
