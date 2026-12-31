"""Recompute the whole-surface comparisons and verify each saved table."""
from traces import *
import bounds16

def main(make):
    v,raw,out=audit()
    d=levels(v)
    p=paired(d)
    bounds=bounds16.interval(d,p)
    out['envelope.csv.gz']=bounds
    out['envelope_counts.csv']=bounds16.summarize(bounds,[])
    out['envelope_depth.csv']=bounds16.summarize(bounds,['depth_bin'])
    roots=pd.concat([span(v,c) for c in 'AB'],ignore_index=True)
    displaced=pd.concat([motion(v,c,g) for c in 'AB' for g in GRIDS],ignore_index=True)
    out.update({'levels.csv.gz':d,'paired.csv.gz':p,'roots.csv.gz':roots,'motion.csv.gz':displaced,
                'motion.csv':motion_stats(displaced),'root_region.csv':root_stats(roots,['region'])})
    for k,cols in [('counts',[]),('cuts',['el_deg','pol']),('depth',['depth_bin'])]:
        out[k+'.csv']=detail(d,cols)
        out['paired_'+k+'.csv']=groups(p,cols)
        out['root_'+k+'.csv']=root_stats(roots,cols)
    for name,t in out.items():save(HERE,name,t,make)
    if make:
        import charts16
        charts16.draw(d,p,roots)
    print('Checked two dense QR solves, four connected meshes, a plain replay,',
          len(d),'level rows,',len(p),'paired rows and',len(roots),'root rows.')
if __name__=='__main__':main(sys.argv[1:]==['generate'])
