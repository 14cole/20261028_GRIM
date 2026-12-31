"""Render the same look, depth and cost tables for either vehicle."""
from settings import GHZ, SPACES
import pandas as pd
import numpy as np

def table(lines,cols,rows):
    lines.extend(['|'+'|'.join(cols)+'|','|---|'+'---:|'*(len(cols)-1)])
    for row in rows:
        assert len(row)==len(cols)
        lines.append('|'+'|'.join(map(str,row))+'|')
    lines.append('')

def write(folder,case,tables):
    d=tables['levels.csv.gz']
    q=d[d.variant.isin(['plain','W1'])]
    v=q[q.variant=='W1']
    z=tables['summary.csv'].set_index(['tag','method','variant'])
    s=['# Drawing '+case+' · paired results','','[Interpretation](README.md) · [Level data](levels.csv.gz) · [Individual cuts](cuts.csv) · [Every depth](depth.csv) · [All QR checks](qr.csv)','',
       'Counts include all 432 samples per frequency. Each quarter turn repeats one of 108 distinct combinations. Pairs are ordinary coupled → W1. The default comparison is the independent, ordinary 16-span-cell Q246 reference. A gain moves inside ±3 dB and a loss moves outside. The fitted comparison uses the same independent mesh with its own weight-one interior fit. Both columns use signed trial minus reference before thresholding.','',
       '## Misses and transitions','']
    rows=[]
    for tag in ('low','center','high'):
        for k in SPACES:
            u,w=[z.loc[(tag,k,key)] for key in ['plain','W1']]
            rows.append([f'[{GHZ[tag]:.4f} · {k}]({tag}_{k}.png)',f'{u.over3:.0f} → {w.over3:.0f}',
                f'{w.gain:.0f} / {w.loss:.0f}', f'{u.fit_miss:.0f} → {w.fit_miss:.0f}',
                f'{w.fit_gain:.0f} / {w.fit_loss:.0f}',f'{w.both_miss:.0f}',f'{u.median_dB:.3f} → {w.median_dB:.3f}',
                f'{u.max_dB:.3f} → {w.max_dB:.3f}'])
    table(s,['GHz and space','Ordinary misses','Gain / loss','Fitted misses','Gain / loss','W1 misses both','Median error, dB','Max error, dB'],rows)
    s+=['## Depth and polarization','',
        'Pool the three frequencies with equal weight, counting every level. Depth is below the ordinary reference peak on that elevation, polarization and frequency cut. Each cell gives the misses before and after the fit.','']
    rows=[]
    for (pol,depth),a in q.groupby(['pol','bin_dB'],sort=True):
        r=[f'{pol} · {depth}–{depth+10} dB',len(a)//(2*len(SPACES))]
        for k in SPACES:
            h=a[a.method==k]
            r.append(' → '.join(str(h[h.variant==x].over3.sum()) for x in ['plain','W1']))
        rows.append(r)
    table(s,['Cut depth','Samples per space',*SPACES],rows)
    s+=['## Independent interior checks','',
        'Body and fin values are RMS components across held positions and incident columns, with incident amplitude one. Inside counts simultaneous improvement on the two held groups. Joint adds a smaller absolute exterior error. The last column counts gains and losses among samples with both interior checks improved. Surface shows the median scaled surface residual after fitting, relative to the scaled drive. See [sector contributions](sectors.csv).','']
    rows=[]
    for tag in ('low','center','high'):
        for k in SPACES:
            u,w=[z.loc[(tag,k,key)] for key in ['plain','W1']]
            rows.append([f'{GHZ[tag]:.4f} · {k}',f'{u.body:.5f} → {w.body:.5f}',f'{u.fin:.5f} → {w.fin:.5f}',
              f'{w.surface:.3%}',f'{w.both_inside:.0f}',f'{w.joint:.0f}',f'{w.joint_gain:.0f} / {w.joint_loss:.0f}'])
    table(s,['GHz and space','Body','Fin','Surface','Inside','Joint','Joint gain / loss'],rows)
    s+=['## Largest remaining absolute level difference in each trial','',
        'Use the first azimuth in a tie. The last column spans the five independent numerical prescriptions on the same control mesh. It does not bound error. Levels are in dBsm, differences, depths and ranges in dB.','']
    rows=[]
    for tag in ('low','center','high'):
        for k in SPACES:
            h=v[(v.method==k)&(v.tag==tag)]
            a=h.loc[h.abs_dB.idxmax()]
            rows.append([f'{a.GHz:.4f} · {k}',f'{a.az_deg}° / {a.el_deg}° {a.pol}',f'{a.ref_dBsm:.3f}',f'{a.depth_dB:.3f}',
                f'{a.original_dBsm:.3f}',f'{a.original_error_dB:+.3f}',f'{a.level_dBsm:.3f}',f'{a.delta_dB:+.3f}',
                f'{a.fit_dBsm:.3f}',f'{a.fit_delta_dB:+.3f}',f'{a.five_range_dB:.3f}'])
    table(s,['GHz and space','Az / el','Ref','Depth','Plain','Diff','W1','Diff','Fitted ref','W1 diff','Range'],rows)
    s+=['## Change the reference at 10 GHz','',
        'Use both grid sizes and prescriptions without refitting the coupled trial. A split means at least one reference passes and another fails. Close means the four reference levels span at most 0.5 dB. [Per-look data](center_refinement.csv.gz) · [All counts](refinement.csv)','']
    rows=[]
    for a in tables['refinement.csv'].itertuples():
        if a.variant not in ('plain','W1'):continue
        rows.append([a.method+' · '+a.variant,a.Q16_miss,a.Q24_miss,a.fit16_miss,a.fit24_miss,
                     a.always_pass,a.always_miss,a.split,a.close_miss])
    table(s,['Space','Q16 miss','Q24 miss','Fit16 miss','Fit24 miss','Pass all','Miss all','Split','Miss all and close'],rows)
    s+=['## CPU seconds and memory','',
        'Build includes the observation work shown separately. Sweep includes all five current spaces, all six settings and any QR tests. W1 times are additional CPU seconds after each ordinary solution. They include the shared SVD and the three scalar filters. RSS is the larger of the build and sweep peaks in MiB. [Full timings](timing.csv)','']
    rows=[]
    for tag in ('low','center','high'):
        h=tables['timing.csv']
        h=h[(h.tag==tag)&(h.variant=='W1')].set_index('method')
        r=h.iloc[0]
        rows.append([f'[{GHZ[tag]:.4f}]({tag}.npz)',f'{r.build_cpu:.1f}',f'{r.probes_cpu:.1f}',f'{r.sweep_cpu:.1f}',
            f'{r.build_wall+r.sweep_wall:.1f}',f'{max(r.build_MiB,r.sweep_MiB):.0f}']+[f'{h.loc[k,"cpu_s"]:.2f}' for k in SPACES])
    table(s,['GHz','Build','Probes','Sweep','Elapsed, s','RSS',*SPACES],rows)
    (folder/'results.md').write_text('\n'.join(s).strip()+'\n',encoding='utf-8')
