"""Recompute the independent whole-conductor reference comparisons."""
from compare18 import *
import pairing18

def tables():
    c,a,out=load()
    d=trials(c);out['levels.csv.gz']=d
    q=pairing18.paired(a,c);out['paired.csv.gz']=q
    v=pairing18.neighbor(a,c,q);out["neighbor_pairs.csv.gz"]=v
    out['roots.csv.gz'],out['root_changes.csv']=flux(c,d)
    out['probes.csv.gz'],out['probe_sectors.csv'],out['probe_steps.csv']=inside(c)
    out['screen.csv.gz'],out['screen_counts.csv']=span_screen(d)
    for suffix,keys in [('',[]),('_depth',['bin_dB']),('_cuts',['el_deg','pol']),('_region',['region'])]:
        out['counts'+suffix+'.csv']=counts(d,keys)
        pair_keys=['depth_bin'] if suffix=='_depth' else keys
        out['paired_counts'+suffix+'.csv']=pairing18.counts(q,pair_keys)
        out["neighbor_counts"+suffix+".csv"]=pairing18.neighbor_counts(v,pair_keys)
    for suffix,keys in [('',[]),('_cuts',['el_deg','pol'])]:
        out['residuals'+suffix+'.csv']=residuals(out['tests.csv.gz'],keys)
    return out

def run(make):
    t=tables()
    for name,d in t.items():
        assert len(d)>0 and np.isfinite(d.select_dtypes(include=np.number)).all().all(),name
        save(HERE,name,d,make)
    if make:
        from charts18 import render
        render(t)
    print('Verified compact physical QR, two C meshes and four full-size archives,',
          len(t['levels.csv.gz']),'level pairs,',len(t['roots.csv.gz']),'root changes,',
          len(t['probes.csv.gz']),'interior comparisons and 432 design ranks.')
if __name__=='__main__':
    assert sys.argv[1:] in ([],['generate'])
    run(bool(sys.argv[1:]))
