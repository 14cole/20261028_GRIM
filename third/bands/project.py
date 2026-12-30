"""Additional angular projection to check for false plateaus in waves.py."""
from waves import fit,shell,sphere,np,X,MU


if __name__=='__main__':
    print('x,mu,facets,cutoff,field_re,field_im,residual,vs_mie_dB,vs_mie_pct,vs_last_dB')
    for x,mu in [(X,MU),(2.,2.)]:
        ref=sphere(x,shell(outer_mu=mu))
        for count in (0,28,56):
            last=None
            for cut in ([16,20] if count==0 else [24,44,68,88,124]):
                z,r=fit(x,mu,cut,count,project=True)
                data=(x,mu,count,cut,z.real,z.imag,r,20*np.log10(abs(z/ref)),100*abs(z/ref-1),
                      '' if last is None else 20*np.log10(abs(z/last)))
                print(','.join(map(str,data)),flush=True)
                last=z
