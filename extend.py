"""Add two rotated repeats for every member of the second set in a fresh campaign."""
from campaign import *
def main2():
    assert __debug__
    root=Path(os.environ['G'])
    with Path("extra.gz").open("xb") as out:
        for i,key in enumerate(SECOND,start=len(FIRST)):
            ref=np.load(Path(os.environ['KEEP'])/(key+'.npy'),allow_pickle=False)
            for r in (1,2):
                order=['auto','2','4']
                k=(i+r)%3
                rows=[]
                for arm in order[k:]+order[:k]:
                    rows.append(run_case(root,key,arm))
                if next(v['width'] for v,_ in rows if v['arm']=='auto')!=1:
                    rows.append(run_case(root,key,'1'))
                for z,x in rows:
                    z.update(repeat=r,vs_auto=[errors(t,u) for t,u in zip(x,ref)])
                    save(out,z)
if __name__=='__main__':main2()
