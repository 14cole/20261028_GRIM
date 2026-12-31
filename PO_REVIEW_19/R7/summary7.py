"""Tables use full-precision signed steps before display rounding."""
from compare7 import *
from tables19 import table

def summary(out):
    q=out['steps.csv']
    d=out['levels.csv.gz']
    v=out['trials.csv']
    t=out['trials.csv.gz']
    s=['# Three grids on D at 7 GHz','','[Report](README.md) · [Complete signed levels](levels.csv.gz) · [All controls](ranges.csv.gz) · [Step counts](steps.csv) · [By cut](steps_cuts.csv) · [By depth](steps_depth.csv)','',
       'Each comparison retains 432 samples, including four rotations of 108 distinct combinations. The b − a and c − b steps share a middle grid. Depth is relative to the earlier peak in the same elevation and polarization. A recovery is a b − a change over 3 dB followed by a c − b change within 3 dB at the same look. New misses are the reverse. The last column counts c − b changes over 0.5 dB among the 224 previously close samples.','',
       '## Full reference grid changes','']
    rows=[]
    for m in CHOICES+['bare','increment']:
        a,b=q[(q.method==m)&(q.pair!='ac')].itertuples()
        assert a.pair=='ab' and b.pair=='bc'
        rows.append([f'[{m}](grid_{m}.png)',f'{a.median_dB:.3f} → {b.median_dB:.3f}',f'{a.max_dB:.3f} → {b.max_dB:.3f}',
                     f'{a.over_half} → {b.over_half}',f'{a.over3} → {b.over3}',b.recovered_3,b.new_3,b.close_over_half])
    table(s,['Prescription','Median, dB','Maximum, dB','Over 0.5','Over 3','Recovered','New','Old close, now over 0.5'],rows)
    s+=['## Largest absolute grid changes','',
        'Range spans the ordinary and W1 total levels on all three grids. For bare and incremental levels it still describes the total connected solution.','']
    rows=[]
    for (m,p),w in d[d.pair!='ac'].groupby(['method','pair'],sort=False):
        x=w.loc[w.abs_dB.idxmax()]
        rows.append([m,p,f'{x.az_deg}° / {x.el_deg:+d}° {x.pol}',f'{x.ref_dBsm:.3f}',f'{x.level_dBsm:.3f}',f'{x.signed_dB:+.3f}',
                     f'{x.depth_dB:.3f}',f'{x.control_range_dB:.3f}'])
    table(s,['Prescription','Grids','Az / el','First, dBsm','Second, dBsm','Step, dB','Depth, dB','Range, dB'],rows)
    s+=['## Interior and root checks','',
        'Root changes compare signed flux summed into 40 common bins. Held field RMS and scaled surface residual refer to the second grid. Grid gains and losses count crossings of 3 dB relative to the ordinary step on that pair.','']
    rows=[]
    for x in q[(q.pair!='ac')&q.method.isin(CHOICES)].itertuples():
        rows.append([x.method,x.pair,f'{x.gain_3} / {x.loss_3}',f'{x.median_root:.2%}',x.root_over10,x.root_silent,
                    f'{x.held_rms:.5f}',f'{x.fin_rms:.5f}',f'{x.surface_rms:.6f}'])
    table(s,['Prescription','Grids','Gain / loss','Median root step','Over 10%','Over 10% with level within 0.5 dB','Held body','Held fin','Surface'],rows)
    s+=['## Testing the old flags','',
        'Each flag uses only a and b. Compare the matching grid step or the four-control level range with 0.5 dB. The outcome uses only the next c − b step. [Both thresholds](flags.csv) · [Old close subset](steps_ab_close.csv) · [All six close](steps_abc_close.csv)','']
    rows=[]
    for x in out['flags.csv'].itertuples():
        if x.flag_dB==.5:
            rows.append([x.method,x.screen,x.target_dB,x.flagged,x.positive,x.hit,x.false_alarm,x.missed,x.clear,f'{x.max_unflagged_dB:.3f}'])
    table(s,['Method','Flag source','Target, dB','Flagged','Over target','Hits','False alarms','Misses','Correct clears','Max unflagged, dB'],rows)
    s+=['## Frozen coupled trials','',
        'All six trial fields come directly from [R4](../R4/D7.npz). Each error is trial minus reference. Choose either ordinary or W1 as the reference, then change only its grid from b to c. The last column counts misses on c among the 224 previously close samples. [All levels](trials.csv.gz) · [Counts](trials.csv) · [By cut](trials_cuts.csv) · [By ordinary depth](trials_depth.csv) · [By W1 depth](trials_fit_depth.csv)','']
    rows=[]
    for (k,m),w in v.groupby(['method','variant'],sort=False):
        a,b=w.itertuples()
        assert a.grid=='b' and b.grid=='c'
        for prefix,ref,p in [('', 'ordinary','ref'),('fit_','W1','fit')]:
            def get(x,key):return getattr(x,prefix+key)
            rows.append([f'[{k} {m}]({k}_{m}_{p}.png)',ref,f'{get(a,"max_dB"):.3f} → {get(b,"max_dB"):.3f}',
                         f'{get(a,"over_half")} → {get(b,"over_half")}',f'{getattr(a,p+"_miss")} → {getattr(b,p+"_miss")}',
                         get(b,'recovered'),get(b,'new'),get(b,'old_close_miss')])
    table(s,['Trial','Control','Maximum, dB','Over 0.5','Over 3','Recovered','New','Old close, over 3'],rows)
    s+=['## Changing the coupled fit on each grid','',
        'For each choice of reference, gains and losses count 3 dB crossings on the same look relative to the ordinary trial in that space. Strong uses weight ten. The final columns count agreement across the six numerical control levels.','']
    rows=[]
    for x in v.itertuples():
        rows.append([x.method,x.variant,x.grid,f'{x.gain} / {x.loss}',f'{x.fit_gain} / {x.fit_loss}',x.all_pass,x.all_miss,x.split])
    table(s,['Space','Variant','Grid','Ordinary gain / loss','W1 gain / loss','Pass all six','Miss all six','Split'],rows)
    s+=['## Largest coupled discrepancies against c','']
    rows=[]
    for (k,m),w in t[t.grid=='c'].groupby(['method','variant'],sort=False):
        for ref in ['ref','fit']:
            x=w.loc[w[ref+'_delta_dB'].abs().idxmax()]
            rows.append([k,m,ref,f'{x.az_deg}° / {x.el_deg:+d}° {x.pol}',f'{x[ref+"_dBsm"]:.3f}',f'{x.level_dBsm:.3f}',
                         f'{x[ref+"_delta_dB"]:+.3f}',f'{x[ref+"_depth_dB"]:.3f}',f'{x.range_dB:.3f}'])
    table(s,['Space','Variant','Control','Az / el','Ref, dBsm','Trial, dBsm','Error, dB','Depth, dB','Range, dB'],rows)
    s+=['## Depth of the c discrepancies','',
        'Miss counts over 3 dB for the six frozen trials. Bins include their lower limits. The W1 bins use W1 peaks and levels. [By cut](trials_cuts.csv)','']
    rows=[]
    for ref,bin_col in [('ref','bin_dB'),('fit','fit_bin_dB')]:
        for (p,h),w in t[t.grid=='c'].groupby(['pol',bin_col],sort=True):
            misses=w.groupby(['method','variant'])[ref+'_miss'].sum()
            rows.append([ref,p,f'{h}–{h+10}',len(w)//6,*[misses[k,m] for k in trial.FEATURES for m in trial.FIT]])
    table(s,['Control','Pol','Depth, dB','Per trial','T12 plain','T12 W1','T12 strong','G12 plain','G12 W1','G12 strong'],rows)
    return '\n'.join(s).strip()+'\n'
