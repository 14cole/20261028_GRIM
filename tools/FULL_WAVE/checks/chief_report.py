"""Retain failures and weak sample changes on the finned PEC body."""
import argparse
from pathlib import Path
import csv
import re
import numpy as np
from .compact_report import collect
from .rocket_suite import detail


def main(save=False):
    data = [(name,row) for name in ('chief','chief64','chief8') for row in collect('rocket_'+name)]
    if save:
        with Path('results/chief_misses.csv').open('w',newline='',encoding='ascii') as f:
            out = csv.writer(f,lineterminator='\n')
            out.writerow(['trial','GHz','az_deg','channel','change_dB','weak'])
            for name,r in data:
                if r['case']!='production':
                    continue
                actual = np.load(r['save'])
                ref = np.load(r['comparison'])
                d = detail(actual,ref)
                assert len(d['misses'])==r['over_3dB']+r['weak_over_3dB']
                for miss in d['misses']:
                    out.writerow([name,r['ghz'],*miss])
    m = data[0][1]
    text = ['# Interior constraints on the finned body','',
        f"Linux x64 {m['cpu']}, {m['threads']} threads, shared host with concurrent checks. "
        "Use the 100 inch metal assembly and all 360 azimuths in the equatorial plane. "
        "The reciprocal electric equation has 20 CHIEF points and 20 different interior "
        "check points. Use the survey mesh. Report the maximum held-out electric field, "
        "relative to incidence, before and after the least-squares fit. Residual measures "
        "the independent projection for the subsidiary linear solves, separate from the "
        "boundary correction introduced by the fit. The number on a refusal is the first "
        "failed residual. Time and memory for refusals run only up to rejection.",'',
        'Field differences use the same [finer control](ROCKET.md) as the combined-field '
        'study. Compare VV and HH per azimuth. The weak column covers looks more than '
        '40 dB below the control peak. No physical truth is available. '
        'The [miss list](chief_misses.csv) contains all differences above 3 dB in magnitude.','',
        '| Trial | GHz | s | MiB | Residual | Held before | Held after | Within 1 dB | Over 3 dB | Worst dB | Weak over 3 | Weak worst dB |',
        '|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for title,r in data:
        prefix = f"| {title} | {r['ghz']:g} | {r['seconds']:.2f} | {r['peak_MiB']:.1f} |"
        if r['case']=='refused':
            residual = re.search(r'check \(([\d.e+-]+)\)',r['reason']).group(1)
            text.append(prefix+f" {residual} | refused | – | – | – | – | – | – |")
        else:
            d = r['details']
            h = d['chief']
            text.append(prefix+f" {d['relative_residual']:.4g} | {h['held_before']:.4g} | "
                        f"{h['held_after']:.4g} | {r['pct_1dB']:.2f}% | {r['over_3dB']} "
                        f"| {r['worst_dB']:.4g} | {r['weak_over_3dB']} | {r['weak_worst_dB']:.4g} |")
    text.extend(['','Use the combined field as the normal closed-metal choice. '
            'The fit reduced interior contamination but did not resolve coarse mesh errors. '
            'These runs predate the additional warning when the unconstrained solution was '
            'unreliable. Current diagnostics also measure the size of the correction per angle.',
            '','## Repeat','',
            'The initial trial used automatic precision at a rank tolerance of 1e−5. '
            'The other trials used double precision and tolerances of 1e−7 and 1e−8. '
            'Prepare the reference fields with the commands for ROCKET.md, then run','','~~~bash',
            'python -m checks.rocket_suite run chief --options \'{"quality":"survey","algorithm":"symmetric","share":0,"chief_points":20}\' --ghz 1.5 3 4 > results/rocket_chief.jsonl',
            'python -m checks.rocket_suite run chief64 --ghz 3 4 --options \'{"quality":"survey","algorithm":"symmetric","share":0,"chief_points":20,"precision":"double","rank_tolerance":1e-7}\' > results/rocket_chief64.jsonl',
            'python -m checks.rocket_suite run chief8 --ghz 4 --options \'{"quality":"survey","algorithm":"symmetric","share":0,"chief_points":20,"precision":"double","rank_tolerance":1e-8}\' > results/rocket_chief8.jsonl',
            'python -m checks.chief_report --collect','~~~',''])
    Path('results/CHIEF.md').write_text('\n'.join(text),encoding='utf8')


if __name__=='__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--collect',action='store_true')
    main(p.parse_args().collect)
