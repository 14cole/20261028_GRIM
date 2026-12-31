"""Compact reference summaries, recomputed from the same full precision tables."""
from compare19 import *

def table(s,names,rows):
    s.extend(['|'+'|'.join(names)+'|','|---|'+'---:|'*(len(names)-1)])
    for row in rows:
        assert len(row)==len(names)
        s.append('|'+'|'.join(map(str,row))+'|')
    s.append('')

def report(out):
    c=out['counts.csv'].set_index(['run','test','method'])
    d=out['levels.csv.gz']
    g=out['range_counts.csv'].set_index('run')
    s=['# Independent grid comparisons','','[Main report](README.md) · [Definitions](method.md) · [Levels and differences](levels.csv.gz) · [Count tables](counts.csv) · [Every depth](counts_depth.csv) · [Cuts](counts_cuts.csv)','',
       'Each row compares 432 samples, including four rotations of 108 distinct columns. Steps subtract grid a from grid b. Depth is below the first peak on that elevation and polarization cut. A miss exceeds 3 dB in absolute magnitude. All fits use only internal electric fields. No measured data enter the comparison.','',
       '## Sensitivity to the grid','',
       'The signed step uses the same prescription on both grids. The median and maximum use absolute values. Gains and losses are relative to the ordinary grid step with the same 3 dB test. All root comparisons sum signed flux into the same 40 physical bins.','']
    r=[]
    for run in RUNS:
        for m in CHOICES:
            z=c.loc[(run,'grid',m)]
            group='grid' if m in ['plain','w1'] else 'other'
            r.append([f'[{run}]({group}_{run}.png)',m,f'{z.median_dB:.3f}',f'{z.max_dB:.3f}',int(z.over_half),int(z.over3),
                f'{z.gain_3:.0f} / {z.loss_3:.0f}',f'{z.max_mm:.3f}',f'{z.median_root:.2%}',int(z.root_over10),int(z.root_silent)])
    table(s,['Case and GHz','Method','Median, dB','Max, dB','Over 0.5','Over 3','Gain / loss','Max complex step, mm','Median root change','Roots over 10%','Of those within 0.5 dB'],r)
    s+=['## Largest step in each comparison','',
        'The last column spans ordinary and W1 levels across both grids at the listed direction. The range measures numerical sensitivity. Absolute error remains unknown.','']
    r=[]
    for run in RUNS:
        for m in CHOICES:
            y=d[(d.run==run)&(d.test=='grid')&(d.method==m)]
            z=y.loc[y.abs_dB.idxmax()]
            r.append([run,m,f'{z.az_deg}° / {z.el_deg:+d}° {z.pol}',f'{z.ref_dBsm:.3f}',f'{z.level_dBsm:.3f}',
                    f'{z.signed_dB:+.3f}',f'{z.depth_dB:.3f}',f'{z.four_range_dB:.3f}'])
    table(s,['Case and GHz','Method','Az / el','Coarse, dBsm','Fine, dBsm','Step, dB','Depth, dB','Range, dB'],r)
    s+=['## Bare, incremental and mixed levels','',
        'The first two comparisons use ordinary a and b levels on the bare hull and on the connected minus bare complex field. The mixed total compares ordinary a against W1 b on the connected vehicle. All three use 432 samples.','']
    r=[]
    for run in RUNS:
        for test,m in [('bare','plain'),('increment','plain'),('ordinary_to_fit','w1')]:
            z=c.loc[(run,test,m)]
            r.append([f'[{run}](parts_{run}.png)',test,f'{z.median_dB:.3f}',f'{z.max_dB:.3f}',int(z.over_half),int(z.over3)])
    table(s,['Case and GHz','Comparison','Median, dB','Max, dB','Over 0.5','Over 3'],r)
    s+=['## Effects of the fit on a fixed grid','',
        'Each entry in the two shift columns counts a change from the ordinary result on that grid. Held field RMS compares Cartesian components across all directions. The last column counts samples where both held body and fin RMS decreased.','']
    r=[]
    for run in RUNS:
        for g0 in GRIDS:
            for m in ['w1','w10']:
                z=c.loc[(run,'fit_'+g0,m)]
                y=d[(d.run==run)&(d.test=='fit_'+g0)&(d.method==m)]
                before=lambda v:np.sqrt(np.mean(v*v))
                tag=run+g0
                r.append([f'[{tag}](fit_{tag}.png)',m,f'{z.max_dB:.3f}',int(z.over_half),int(z.over3),
                          f'{before(y.first_held):.5f} → {z.rms_held:.5f}',
                          f'{before(y.first_fin):.5f} → {z.rms_fin:.5f}',int(z.inside_down)])
    table(s,['Case, GHz and grid','Method','Max shift, dB','Over 0.5','Over 3','Held body','Held fin','Both lower'],r)
    s+=['## Weak levels','',
        'Each cell gives the number of grid steps over 3 dB divided by the samples in that bin. Depth uses the coarse peak and level separately for each method. Bins include their lower endpoints.','']
    r=[]
    for key,v in d[d.test=='grid'].groupby(['run','pol','bin_dB'],sort=True):
        run,p,h=key
        m=v.groupby('method').over3.agg(['sum','size']).reindex(CHOICES,fill_value=0)
        r.append([run,p,f'{h}–{h+10}',*[f'{x} / {n}' if n else '—' for x,n in m.values]])
    table(s,['Case and GHz','Polarization','Depth, dB','Ordinary','Weight 0.1','W1','Weight 10','Half'],r)
    s+=['## Four and ten controls','',
        'Four controls are the two grids with ordinary and W1 solutions. Ten controls include every fitting prescription on both grids. [All levels](range.csv.gz) · [By depth](range_counts_depth.csv)','']
    table(s,['Case and GHz','Four within 0.5 dB','Four over 3 dB','Max of four, dB','Ten over 3 dB','Max of ten, dB'],
        [[k,int(z.four_close),int(z.four_over3),f'{z.max_four_dB:.3f}',int(z.ten_over3),f'{z.max_ten_dB:.3f}'] for k,z in g.iterrows()])
    s+=['## Paired design comparisons','',
        'At 5 GHz an entry with a different sign is opposite the change on ordinary b. The sixteen possible pairings of grid and fit are also enumerated. [Every pair](paired.csv.gz) · [Selection rules](method.md) · [Depth tables](paired_counts_depth.csv) · [By cut](paired_counts_cuts.csv)','']
    r=[]
    for case in 'SOK':
        q=out['paired.csv.gz']
        q=q[q.case==case]
        for sel in ['all','eligible','fit_eligible','four_eligible','four_stable','cross','four_cross']:
            h=q if sel=='all' else q[q[sel]]
            r.append([f'[{case}](design_{case}.png)',sel,len(h),h.a_flip.sum(),h.fit_b_flip.sum(),h.fit_a_flip.sum(),
                      h.all_signs_agree.sum(),h.all_pairs_pass.sum(),f'{h.all_pairs_dB.max():.3f}' if len(h) else '—'])
    table(s,['Variant','Selection','Count','a flips','W1 b flips','W1 a flips','16 agree on sign','16 within 3 dB','Worst gap, dB'],r)
    s+=['## Cost','',
        'Measured on a shared host. Peak process memory includes the matrix arrays. Fit-stage time starts when the reciprocal products are ready. It omits their preparation. [Timings and residual checks](timing.csv)','']
    r=[]
    for z in out['timing.csv'].itertuples():
        r.append([f'[{z.run}]({z.run}.npz)',f'{z.build_cpu_s:.1f}',f'{z.solve_cpu_s:.1f}',f'{z.cpu_s:.1f}',
                  f'{z.elapsed_s:.1f}',f'{z.peak_MiB:.0f}',f'{z.fit_cpu_s:.3f}',f'{z.fit_peak_gain_MiB:.1f}'])
    table(s,['Case, GHz and grid','Build CPU, s','Solve CPU, s','Total CPU, s','Elapsed, s','Peak MiB','Fit-stage CPU, s','Fit-stage peak gain, MiB'],r)
    return '\n'.join(s).strip()+'\n'
