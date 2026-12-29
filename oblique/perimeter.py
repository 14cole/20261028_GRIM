"""Replay the narrow-radius counterexample through actual GHOST line expansion."""
from ring import *
from ghost_backend.assembly.line_expansion import SeamCoefficients, ELECTRIC_LINE, expand_perimeter

def demo(parts,n,er,mr,radius=12.):
    theta=np.linspace(0.,2*np.pi,parts+1)
    pts=radius/1000.*np.column_stack((np.cos(theta),np.sin(theta),0.*theta))
    seg=np.stack((pts[:-1],pts[1:]),axis=1)
    # First quadrant lit chord midpoint tilts. Include f itself as final support.
    c=np.r_[np.sin((np.arange(parts//4)+.5)*2*np.pi/parts),1.]
    tab=2j*np.conj(np.array([groove(K*z,0.,er,mr,6.,N=n).diagonal(axis1=-2,axis2=-1) for z in c]))
    coeff=SeamCoefficients(10.,PHI,tab[-1,:,0],tab[-1,:,1],convention=ELECTRIC_LINE,
              slant_frequencies_ghz=10*c,slant_tm=tab[:,:,0],slant_te=tab[:,:,1])
    F=expand_perimeter(seg,coeff,lambda x:x,np.array([[1.,0.,0.]]))
    return 1000.*np.conj([F['F_vv'][0],F['F_hh'][0]])

if __name__=='__main__':
    er,mr=LAYERS['absorber']
    exact=ring(12.,6.,er,mr,N=40).diagonal()
    print('ring reference, mm',exact)
    for parts,n in [(128,20),(256,40),(512,80)]:
        approx=demo(parts,n,er,mr)
        print(parts,n,approx,'error dB',20*np.log10(abs(approx/exact)))
        assert abs(20*np.log10(abs(approx[0]/exact[0])))>3.
