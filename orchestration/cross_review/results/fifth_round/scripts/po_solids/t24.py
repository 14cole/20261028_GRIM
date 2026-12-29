"""t24.py TREE GHZ HEIGHT_MM WIDTH_MM: how much a flat strip along the tube counts, by PO alone with and without it (v265 takes it out of the estimate, and GHOST's outline doesn't have it)"""
from bod import *
from lvl import *
g,h,w=float(sys.argv[2]),float(sys.argv[3])/1e3,float(sys.argv[4])/1e3; L,R=3.,.1; one=[*ogive(L,R,.4),(R,0),(0,0)]; B=rev(one,120,0,None); c=np.degrees(w/R); S=saddle(R,h,.5,2.,c,-c/2,int(120*max(1,round(20/c*3))))
az=np.r_[np.arange(0,80,4.),np.arange(80,101,.25),np.arange(104,181,4.)]; f,r=fields(np.concatenate([B,S]),g,az,round_=False),fields(B,g,az,round_=False)
tell(f'{TREE} {g} GHz strip {1e3*h:g} x {1e3*w:g} mm: with less without, PO alone',f,r,az); i=np.argsort(-np.abs(db(f)-db(r)).max(1)*(db(r).max(1)>db(r).max()-30))[:5]; print([(float(az[k]),db(r)[k].round(1).tolist(),db(f)[k].round(1).tolist()) for k in i])
