"""Analytic limiting form of the layer update, scoped to this study."""
from airlimit import *
def finite_law(skin,mat,frequency,scale,angles):
    # Separate tan(q u)/q. Its limit is u for either sign of q.
    k=2*np.pi*frequency*1e9/299792458*scale
    s2=np.sin(np.deg2rad(angles))**2
    z=np.zeros((2,len(s2)),complex)
    assert skin.media
    heights=[height for _,height,_ in skin.lines]
    for m,hi,lo in reversed(list(zip(skin.media,heights,heights[1:]))):
        eps,mu=mat.get_medium(m,frequency)
        q2=complex(eps*mu)-s2
        q=np.sqrt(q2)
        u=k*(hi-lo)
        t=1j*np.divide(np.tan(q*u),q,out=np.full_like(q,u),where=q!=0)
        z[0]=(z[0]+t*q2/eps)/(1+t*eps*z[0])
        z[1]=(z[1]+t*mu)/(1+t*q2*z[1]/mu)
    z[1]=np.divide(1,z[1],out=np.full_like(z[1],np.inf),where=z[1]!=0)
    return z
def check():
    x=np.r_[looks,ft.CHECK_LOOKS]
    for u in ('meters','inches'):
        for h in [.01,.02,.04,.06]:
            text=airtext(u,h)
            snap=build_geometry_snapshot(*parse_geometry(text))
            skin,radii,jobs=ft._runs(snap,u,10,True,1.5)
            _,_,mat,scale=prepare_geometry(jobs[-1][3],None,u,mode='bor')
            z=finite_law(skin,mat,10,scale,x)
            assert np.all(np.isfinite(z)) and z[0,x==90]==0
            assert abs(z[1,x==90]-1/(1j*2*np.pi*h))<1.e-12
            with np.errstate(all='ignore'):
                orig=np.array(ft.skin_admittances(skin,mat,10,scale,x))
            np.testing.assert_allclose(z[:,x!=90],orig[:,x!=90],rtol=1.e-12,atol=1.e-12)
            for eps in ('3 -0.03 1 0','4 -0.4 1.2 -0.3','8 -0.05 1 0'):
                snap=build_geometry_snapshot(*parse_geometry(text.replace('1 1 0 1 0\n','1 '+eps+'\n')))
                skin,radii,jobs=ft._runs(snap,u,10,True,1.5)
                _,_,mat,scale=prepare_geometry(jobs[-1][3],None,u,mode='bor')
                z=finite_law(skin,mat,10,scale,x)
                np.testing.assert_allclose(z,ft.skin_admittances(skin,mat,10,scale,x),rtol=1.e-12,atol=1.e-12)
    print('Finite air limit at grazing in 8/8. Matched 24/24 lossy controls including grazing, both polarizations.')
if __name__=='__main__':check()
