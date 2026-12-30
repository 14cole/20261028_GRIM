"""Categorize which pairs of surface labels are actually used at each axial joint."""
from union import union
from wall import *
def run():
    records=[]
    for name,(r,w,n,labels) in CASES.items():
        for style in ['mixed','union']:
            if style=='mixed':b,e=setup(r,w,n,'mixed',labels)
            else:
                t,s,_,_=union(r,w,n,labels,False)
                b=me.MeshBody(me.MeshShape(t,skin=s),bounces=1);e=b.edges_at(BAND)
            for station,test,pair in [('front',e.middle[:,0]>0,labels[:2]),('rear',e.middle[:,0]<0,labels[1:])]:
                sel=inner(e)&test
                for one,two in np.unique(e.skins[sel],axis=0):
                    keep=sel&(e.skins==[one,two]).all(axis=1)
                    effective=e.length[keep] @ e.share[keep] @ e.rungs
                    for j,f in enumerate(FS):
                        records.append(dict(case=name,style=style,station=station,GHz=f,first=one,second=two,
                            nominal_pair=set((one,two))==set(pair),pieces=int(keep.sum()),
                            weighted_mm=effective[j]*1000,fraction=effective[j]/(2*n*r*np.sin(np.pi/n))))
    with (HERE/'pieces.csv').open('w',newline='') as fp:
        writer=csv.DictWriter(fp,fieldnames=records[0].keys(),lineterminator='\n')
        writer.writeheader();writer.writerows(records)
if __name__=='__main__':run()
