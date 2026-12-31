"""Reconstruct every result from the stored complex amplitudes and root vectors."""
from results import *
sys.path.insert(0,str(HERE))

def main(make):
    z=dict(np.load(HERE/'currents.npz'))
    assert z['what']=='original'
    audit(z,'A',False)
    save(HERE,'replay.csv',replay(z,R15/'R1/A_S.npz'),make)
    d=levels(z,'A',False)
    assert d.eight.sum()==292*len(z['labels'])
    assert d.components.sum()==168*len(z['labels'])
    p=transitions(z,'A',d)
    s=screening(z,'A',d)
    report(HERE,d,p,s,costs(z,'A'),make)
    assert [d[d.method==k+'12'].over3.sum() for k in 'TLG']==[208,24,36]
    if make:
        from draw import figures
        figures(HERE,d,'A',False)
    print('Verified 21 trial spaces, nesting, the original 12-cell results,',len(d),'levels and',len(p),'changes.')
if __name__=='__main__':main(sys.argv[1:]==['generate'])
