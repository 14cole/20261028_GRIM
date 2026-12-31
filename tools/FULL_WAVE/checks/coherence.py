"""Replay the local complex change diagnostic on every matched airframe cut."""
from pathlib import Path
import csv

import numpy as np

from fullwave.refinement import compare,compare_samples,phase,MAIN,WEAK
from .matched_report import restore,LABEL


ROOT = Path('results')


def write():
    fields = restore()
    out = ['# Phase changes that pass a magnitude check','',
           'Replay the [isolated conductor sweeps](MATCHED.md) without solving again. '
           'Use the fine control as the first argument to the in-run verification '
           'function. The sign below is fine minus the candidate. Take all 360 '
           'equatorial angles and both co-polar channels of the 100 inch assembly '
           'rocket. A change measures sensitivity, with unknown physical error.','',
           'Compute the distance between two complex amplitudes divided by the larger '
           'magnitude. The thresholds below equal the relative distance for a change '
           'in magnitude alone of 1 dB or 3 dB. A sample counts in the main set if '
           'either field reaches −40 dB relative to the fine peak. Between −40 and '
           '−80 dB use the weaker threshold. Continue recording changes at deeper '
           'nulls but exclude them from the alerts.','',
           f'The relative limits are {MAIN:.6f} and {WEAK:.6f}. Extra counts samples '
           'whose magnitudes agree within the indicated threshold but whose complex '
           'difference is larger. List all such cases in [the CSV](coherent_misses.csv). '
           'Use the absolute principal angle in degrees for the largest extra phase. '
           'The first two error columns use the entire cut, including its weakest '
           'contributions.','',
           '| GHz | Candidate | ΔF / fine peak | Worst ΔF in m | Main >1 dB | Main extra | Weak >3 dB to −80 | Weak extra | Largest extra phase |',
           '|---:|:---|---:|---:|---:|---:|---:|---:|---:|']
    with (ROOT/'coherent_misses.csv').open('w',encoding='ascii',newline='') as f:
        w = csv.writer(f,lineterminator='\n')
        w.writerow(['GHz','method','azimuth_deg','channel','band','signed_dB',
                    'phase_deg','absolute_difference_m','relative_to_larger'])
        for (g,name),data in fields.items():
            if name=='reference':
                continue
            x,y = fields[g,'reference'][:,:2],data[:,:2]
            s = compare_samples(x,y)
            angle = phase(x,y,s.peak)
            d = dict(alerts=[])
            compare(x,y,d)
            visible = ~s.main & (s.stronger>=s.peak*1.e-4)
            strong = s.main & (abs(s.db)<=1.) & (s.relative>MAIN)
            weak = visible & (abs(s.db)<=3.) & (s.relative>WEAK)
            flag = strong|weak
            assert flag.sum()==d['check_phase_extra_count']
            assert np.isfinite(angle[flag]).all()
            worst = float(abs(angle[flag]).max(initial=0.))
            out.append(f"| {g:g} | {LABEL[name]} | {d['check_complex_peak']:.4g} | "
                       f"{abs(s.delta).max():.5g} | {d['check_over_1db_count']} | {strong.sum()} | "
                       f"{(visible & (abs(s.db)>3.)).sum()} | {weak.sum()} | {worst:.3f} |")
            for i,j in np.argwhere(flag):
                w.writerow([g,name,i,['VV','HH'][j],'main' if strong[i,j] else 'weak',
                            s.db[i,j],angle[i,j],abs(s.delta[i,j]),s.relative[i,j]])
    out.extend(['','Recompute this table and its exceptions from the checked-in fields '
        'with `python -m checks.coherence`. The linked comparison gives the processor, '
        'wall time and peak memory of each original sweep. See '
        '[the verification tests](../checks/test_review.py) for surface and volume '
        'round trips, zeros, reordering, phase wrapping and interrupted output.',''])
    (ROOT/'COHERENCE.md').write_text('\n'.join(out),encoding='utf8')


if __name__=='__main__':
    write()
