"""Compare finished GRIM arrays. Report the worst location for every frequency."""
import sys,csv
from pathlib import Path
from bench import *
from bench import _load_grim
def compare(d,trial='fast'):
    tags=['base',trial]
    with open(d.name+'_diff.csv','w',newline='') as out:
        w=csv.writer(out)
        w.writerow('output GHz samples exact_zero_pairs max_abs_F_m max_relative_to_peak max_abs_dB dB_signed az el pol down_dB within3'.split())
        for suffix in ('','_parts'):
            ref,alt=[_load_grim(str(d/k/('vehicle'+suffix+'.grim'))) for k in tags]
            for key in ('azimuths','elevations','frequencies','polarizations'):
                np.testing.assert_array_equal(ref[key],alt[key])
            for i,f in enumerate(ref['frequencies']):
                a,b=[v['_amp'][:,:,i] for v in [ref,alt]]
                diff=abs(b-a)
                zeros=(abs(a)==0)&(abs(b)==0)
                with np.errstate(divide='ignore',invalid='ignore'):
                    e=np.where(zeros,0.,20*np.log10(abs(b)/abs(a)))
                q=np.unravel_index(abs(e).argmax(),e.shape)
                down=20*np.log10(abs(a[:,q[1],q[2]]).max()/abs(a[q]))
                w.writerow([suffix or 'whole',f,a.size,zeros.sum(),diff.max(),diff.max()/abs(a).max(),abs(e[q]),e[q],
                    ref['azimuths'][q[0]],ref['elevations'][q[1]],ref['polarizations'][q[2]],down,np.sum(abs(e)<=3)])
            print(suffix,'max complex',abs(ref['_amp']-alt['_amp']).max())
            del ref,alt
if __name__=='__main__':compare(Path(sys.argv[1]))
