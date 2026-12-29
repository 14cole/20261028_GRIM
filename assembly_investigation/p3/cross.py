"""An oblate axisymmetric test with nonzero cross-polarization."""
from phase import *
from modal import solve_body
from ghost_backend.assembly.fields import _load_grim
zrad=.049
def compare(mode,N):
    if mode=='independent':
        def shape(b):
            a=(np.arange(N)+b)*np.pi/N
            nz,nr=-np.cos(a)/zrad,np.sin(a)/R
            L=np.hypot(nz,nr)
            return np.c_[R*np.sin(a),dy-zrad*np.cos(a),nr/L,nz/L]/.0254
        x,v=[shape(b) for b in [.5,.84]]
        for g in [x,v]:g[:,2:]*=.0254
        p=x.copy()
        p[:,:2]-=p[:,2:]*.49
        u=np.array([[blind.view(a,e)[0] for e in el] for a in az])
        y=np.array([0.,1.,0.])
        F,e,_=solve_body((x,p,v),f,np.degrees(np.arcsin(u[...,1])).ravel(),0.,16,11)
        print(mode,N,'residual',e,flush=True)
        # Flatten symmetric eigenchannels into the native V-down/H basis.
        val=np.zeros((*u.shape[:2],3),complex)
        for m,(i,j) in enumerate(np.ndindex(u.shape[:2])):
            h=np.array([-np.sin(np.radians(az[i])),np.cos(np.radians(az[i])),0.])
            V=np.cross(h,u[i,j])
            para=y-u[i,j,1]*u[i,j]
            if np.linalg.norm(para)<1e-10:para=h
            para/=np.linalg.norm(para)
            w=np.array([V@para,h@para])
            M=np.eye(2)*F[0,m]+np.outer(w,w)*(F[1,m]-F[0,m])
            val[i,j]=M[0,0],M[1,1],M[0,1]
        return val
    with tempfile.TemporaryDirectory() as temp:
        d=Path(temp)
        t=np.linspace(0,np.pi,N+1)
        line=np.c_[R*np.sin(t),zrad*np.cos(t)+dy]
        line[[0,-1],0]=0.
        r=solve_bor(line,f*1e9,th)
        path=d/'base.grim'
        save_monostatic_grim({f:dict(theta_deg=th,amp_vv=r['amp_vv'],amp_hh=r['amp_hh'])},line,str(path),
                             azimuths_deg=az,elevations_deg=el,axis_az_deg=90.,axis_el_deg=0.)
        car=Vehicle(path,shadow=False)
        out=car.build(d/'total.grim')
        g=RcsGrid.load(str(out.output_path))
        F=np.stack([[dataset_cut(g,'azimuth',elevation_index=j,polarization=q).field
                      for q in ['VV','HH','VH']] for j in range(len(el))],axis=1).transpose(2,1,0)
        np.testing.assert_allclose(F,_load_grim(str(path))['_amp'][:,:,0,:3]*SCALE,atol=1e-12)
        return F
if __name__=='__main__':
    ref0,ref=map(lambda n:compare('independent',n),[36,48])
    a0,a=map(lambda n:compare('BoR',n),[32,64])
    with open('cross.csv','w',newline='') as out:
        w=csv.writer(out)
        w.writerow('pol az el ref_dBsm down_dB ref_change_dB bor_change_dB error_dB phase_error_deg'.split())
        for i,j,k in np.ndindex(ref.shape):
            idx=i,j,k
            if abs(ref[idx])<1e-9:continue
            db=lambda q:20*np.log10(abs(q))
            w.writerow([['VV','HH','VH'][k],az[i],el[j],db(ref[idx]),db(ref[:,j,k]).max()-db(ref[idx]),
                        db(ref0[idx]/ref[idx]),db(a0[idx]/a[idx]),db(a[idx]/ref[idx]),np.angle(a[idx]/ref[idx],deg=True)])
