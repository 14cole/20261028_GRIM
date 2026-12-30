"""Independent same-facet controls at a second sampled frequency."""
from waves import fit,X,MU,shell,sphere,np


if __name__=='__main__':
    x=X+.004
    ref=sphere(x,shell(outer_mu=MU))
    print('x,mu,facets,cutoff,field_re,field_im,residual,vs_mie_dB,vs_mie_pct,vs_last_dB')
    for faces,cuts in [(0,[16,20]),(28,[124,184,240])]:
        last=None
        for cut in cuts:
            z,r=fit(x,MU,cut,faces,project=True,scaled=True)
            data=(x,MU,faces,cut,z.real,z.imag,r,20*np.log10(abs(z/ref)),100*abs(z/ref-1),
                  '' if last is None else 20*np.log10(abs(z/last)))
            print(','.join(map(str,data)),flush=True)
            last=z
