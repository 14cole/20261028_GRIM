"""Independent numerical checks of the neighboring-frequency archive."""
from analyze17 import *

def main(make):
    z,t,c,e=load()
    data=compare(z)
    assert len(data)==432*(8*len(PAIR)+4*len(z))
    selected=data[(data.method.isin(['plain','w1']))&(data.field=='total')]
    # Signed differences obey the telescoping identity in dB on the same grids.
    for label in ('plain','w1'):
        def step(test):
            return selected[(selected.test==test)&(selected.method==label)].signed_dB.to_numpy()
        np.testing.assert_allclose(step('across'),step('up')-step('down'),atol=1.e-13,rtol=0.)
    root,root_summary=roots(z)
    q,probe_summary=probes(z)
    details,spectra=pattern(z)
    observed,inferred=probe_steps(z)
    t['region']=np.where(t.el_deg==0,'broadside','oblique')
    output={'parts.csv.gz':parts(data),'midpoint.csv':midpoint(z),'levels.csv.gz':data,'timing.csv':c,'replay.csv':e,'tests.csv.gz':t,
            'probe_steps.csv.gz':observed,'probe_steps.csv':inferred,
            'roots.csv.gz':root,'root_changes.csv':root_summary,'probes.csv.gz':q,
            'probe_sectors.csv':probe_summary,'patterns.csv.gz':details,'patterns.csv':spectra}
    for name,by in [('summary',[]),('cuts',['el_deg','pol']),('depth',['bin_dB']),('region',['region'])]:
        output[name+'.csv']=summarize(data,by)
    for name,by in [('residuals',[]),('residual_cuts',['el_deg','pol'])]:
        output[name+'.csv']=t.groupby(['run','method']+by,sort=False).agg(
            n=('az_deg','size'),fit=('inner','mean'),body=('held','mean'),body_max=('held','max'),
            fin=('fin','mean'),fin_max=('fin','max'),surface=('surface','mean'),
            root_mean=('root_change_rel','mean'),root_max=('root_change_rel','max'),
            body_worse=('held_worse','sum'),fin_worse=('fin_worse','sum')).reset_index()
    for name,frame in output.items():
        assert np.isfinite(frame.select_dtypes(include=np.number)).all().all(),name
        save(HERE,name,frame,make)
    if make:
        from charts17 import render
        render(data,q,root,root_summary)
    print('Verified three Q246 frequencies, previous center and 28 kHz controls,',
          len(data),'level pairs,',len(root),'root changes and',len(q),'interior records.')

if __name__=='__main__':
    assert sys.argv[1:] in ([],['generate'])
    main(len(sys.argv)==2)
