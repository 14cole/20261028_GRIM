"""Replay the controls and every individual leveled and complex comparison."""
from pairing19 import *
def tables(data,proj,f):
    d=levels(data);r=flux(data,proj,d)
    design,cross=designs(data)
    screen=screens(data)
    parts=components(data)
    f['components.csv.gz']=parts
    for c in data:
        s=screen[(screen.case==c)&(screen.method=='plain')&(screen.test=='span')&(screen.limit_dB==.5)]
        np.testing.assert_allclose(s.six_range_dB,design[c+'_six_range_dB'],atol=2.e-12,rtol=0)
    f['screen.csv.gz']=screen
    complex_changes=complex_design(data)
    steps=complex_steps(data)
    f.update({'levels.csv.gz':d,'roots.csv.gz':r,'paired.csv.gz':design,
            'pairings.csv.gz':cross,'changes.csv.gz':complex_changes,
            'complex_steps.csv.gz':steps,'currents.csv':current_counts(r)})
    for suffix,keys in [('',[]),('_depth',['bin_dB']),('_cuts',['el_deg','pol']),('_region',['region'])]:
        f['counts'+suffix+'.csv']=level_counts(d,keys)
        f['screen'+suffix+'.csv']=screen_counts(screen,keys)
        f['components'+suffix+'.csv']=level_counts(parts,keys)
        cols=['depth_bin'] if suffix=='_depth' else keys
        f['changes'+suffix+'.csv']=count(complex_changes,cols)
        f['complex_steps'+suffix+'.csv']=count(steps,cols)
        f['paired'+suffix+'.csv']=rank_counts(design,cols)
    for control,(grid,k) in CONTROLS.items():
        w=complex_changes[(complex_changes.grid==grid)&(complex_changes.method==CHOICES[k])]
        np.testing.assert_allclose(design[control+'_change_dB'],w.change_dB,atol=2.e-12,rtol=0)
    return f

def main(make):
    f=tables(*load())
    for name,d in f.items():
        assert len(d)>0 and np.isfinite(d.select_dtypes('number')).all().all(),name
        save(HERE,name,d,make)
    if make:
        from plots19 import render
        render(f)
    print('Verified compact QR, physical roots and 192 harmonics on both drawings,',
          len(f['levels.csv.gz']),'level comparisons,',len(f['changes.csv.gz']),'complex field pairs,',
          len(f['complex_steps.csv.gz']),'mesh steps in C minus A and',len(f['pairings.csv.gz']),'independent reference combinations.')
if __name__=='__main__':
    if not __debug__:raise RuntimeError('Enable assertions to verify this report.')
    assert sys.argv[1:] in ([],['generate'])
    main(bool(sys.argv[1:]))
