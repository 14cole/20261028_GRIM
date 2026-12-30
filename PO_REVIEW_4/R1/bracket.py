"""One-dimensional control for the exact input to Joints._narrowed, including short contacts."""
import csv
import numpy as np
from candidate import HERE, checks, joints, Changed
from trial import CheckedJoints

def evaluate(cls,level,cut,limit):
    edge=600.e-6
    start=np.array([np.nextafter(cut,0.),cut,np.nextafter(cut,np.inf),cut-edge,cut-.25*edge,cut,cut+.25*edge])
    stop=np.where(np.arange(7)<4,np.inf,start+.5*edge)
    expected=start<=cut
    p=np.zeros((len(start),1,3))
    n=np.zeros((len(start),2,3))
    n[:,:,2]=1.
    into=np.zeros_like(n)
    into[:,:,0]=1.
    a=object.__new__(cls)
    a.cutoffs=np.unique([cut,limit])
    a.level=level
    trials=[]
    def covered(points,into,normals,rise,part):
        x=points[:,0]
        trials.append(x.size)
        hit=(start[part]<=x)&(x<=stop[part])
        return hit,np.where(hit,x*.01,0.)
    a._covered=covered
    dist,gap=a._feet(p,into,n,np.zeros((len(p),2)),np.arange(len(p)),limit)
    assert (dist[:,0,0]==dist[:,0,1]).all()
    return expected,dist[:,0,0],gap[:,0,0],len(trials)

def main():
    rung=checks.m.rungs_of(checks.m.C0/(np.linspace(1,10,501)*1.e9))[0]
    thresholds=.5*joints.JOINED*rung
    rows=[]
    for length in [.037,.2,.994,1.23,2.8,9.3]:
        level=joints._LEVEL*length
        cuts=np.unique(np.maximum(thresholds,level))
        for lower in cuts[:-1]:
            for upper in cuts[cuts>lower]:
                for name,cls in [('stock',joints.Joints),('round3',CheckedJoints),('candidate',Changed)]:
                    expected,a,ua,na=evaluate(cls,level,lower,lower)
                    _,b,ub,nb=evaluate(cls,level,lower,upper)
                    visible=(a<=lower)&(b<=lower)
                    rows.append([name,length,lower,upper,len(a),np.count_nonzero(expected!=(a<=lower)),
                            np.count_nonzero(expected!=(b<=lower)),np.count_nonzero((a<=lower)!=(b<=lower)),
                            np.count_nonzero(visible & (a!=b)),np.count_nonzero(visible & (ua!=ub)),na,nb])
    fields='mode extent_m cutoff_m extra_m n wrong_alone wrong_extended changed_class changed_foot changed_gap queries_alone queries_extended'
    with (HERE/'evidence'/'brackets.csv').open('w') as fp:
        w=csv.writer(fp,lineterminator='\n')
        w.writerow(fields.split())
        w.writerows(rows)
    for name in ('stock','round3','candidate'):
        numbers=np.array([a[4:] for a in rows if a[0]==name])
        print(name,numbers.sum(0),numbers.mean(0)[-2:])
        if name=='candidate':assert not numbers[:,1:6].any()
if __name__=='__main__':main()
