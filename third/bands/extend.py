"""Check high angular orders beyond multiple facet harmonics without overflow."""
from waves import fit,X,MU,shell,sphere,np
import csv
from pathlib import Path


if __name__=='__main__':
    ref = sphere(X,shell(outer_mu=MU))
    baseline = next(row for row in csv.DictReader(Path('project.csv').open())
                    if float(row['x'])==X and row['facets']=='28' and row['cutoff']=='124')
    last=complex(float(baseline['field_re']),float(baseline['field_im']))
    print('x,mu,facets,cutoff,field_re,field_im,residual,vs_mie_dB,vs_mie_pct,vs_last_dB')
    for cut in (124,184,240,268):
        z,r=fit(X,MU,cut,28,project=True,scaled=True)
        if cut==124:
            assert abs(z/last-1)<1e-8
        data=(X,MU,28,cut,z.real,z.imag,r,20*np.log10(abs(z/ref)),100*abs(z/ref-1),20*np.log10(abs(z/last)))
        print(','.join(map(str,data)),flush=True)
        last=z
