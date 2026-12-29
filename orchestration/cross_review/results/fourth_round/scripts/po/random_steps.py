"""random_steps.py TREE SEED COUNT SECONDS [OUT.npz]: rockets 8 in wide with one to four random small steps, gaps and rings on the skin, sharp or rounded, and a sharp or
rounded rear rim, bare metal, 1 to 4 GHz, looks all around, PO without bounces less GHOST's exact solution for round bodies. Old is the version without the
rule for small roundings; trial counts the faces of low steps that look away from the radar too (back_faces.py, not in GRIM). Printed are the bodies where the rule makes a sector worse by more than 1.5 dB on average, and the statistics of all."""
from lib import *
exec((Path(__file__).with_name('low_steps.py')).read_text().split("\nkind=sys.argv[2]")[0].split('from lib import *')[1])
from GRIM_Backend.po.calculation.mesh_estimate import _phase_integral, C0
exec((Path(__file__).with_name('back_faces.py')).read_text().split("\nif __name__=='__main__':")[0].split('exec(TEXT)')[1])
seed,count,seconds=int(sys.argv[2]),int(sys.argv[3]),float(sys.argv[4]); rng=np.random.default_rng(seed); begun=time.time()
asp=np.array([0,1,2,3,5,7,10,14,18,22,26,30,40,50,60,70,80,85,95,100,110,120,130,140,150,156,162,168,173,177,180.]); sector={'0-10':asp<=10,'10-30':(asp>10)&(asp<=30),'30-150':(asp>30)&(asp<150),'150-180':asp>=150}
def random_line(g):
    """nose, then small features from 22 in behind the tip on, then the rear end"""
    wave=11.80285/g; whole=[(4.,-20.)]; sharp=[]; r=4.; z=-20.; told=[]; places=[]
    for _ in range(int(rng.integers(1,5))):
        z-=float(rng.uniform(2.,10.)); h=float(np.exp(rng.uniform(np.log(.008),np.log(.25))))*wave; w=float(np.exp(rng.uniform(np.log(.02),np.log(1.))))*wave; h=min(h,.8); w=max(w,.03)
        kind=str(rng.choice(['step','back','gap','ring'])); s={'step':1,'back':-1,'gap':-1,'ring':1}[kind]
        if kind in ('back','gap') and r-h<2.5: s,kind=1,'step'
        if kind in ('step','back'): whole+=[(r,z),(r+s*h,z)]; r+=s*h; told.append(f'{kind} {h/wave:.3f}')
        else: whole+=[(r,z),(r+s*h,z),(r+s*h,z-w),(r,z-w)]; z-=w; told.append(f'{kind} {h/wave:.3f}x{w/wave:.2f}')
        places.append((z-.02,z+(w if kind in ('gap','ring') else 0)+.02,h)); n=2 if kind in ('step','back') else 4; sharp+=[(0. if rng.random()<.5 else float(rng.uniform(.1,.35))*min(h,w if n==4 else h)) for _ in range(n)]
    z-=float(rng.uniform(3.,12.)); fillet=0. if rng.random()<.5 else float(rng.choice([1/32,1/16,1/8,1/4])); whole+=[(r,z),(0.,z)]; sharp.append(fillet); told.append(f'rear rim {fillet:.3f} in')
    mid=[p for i,q in enumerate(whole[1:-1]) for p in corner(whole[i],q,whole[i+2],sharp[i],int(rng.integers(3,9)))]
    return ogive(4,20,40)+mid+[(0.,z)],', '.join(told),places
total={'old':[],'new':[],'trial':[]}; done=worse=better=0; kept=[]
while done<count and time.time()-begun<seconds:
    g=float(np.round(np.exp(rng.uniform(0,np.log(4.))),2)); l,told,places=random_line(g)
    try: ex=exact3(l,g,asp)
    except Exception as e: print(f'  GHOST refuses {told} at {g} GHz: {str(e)[:80]}'); continue
    tri=turned(l,int(rng.choice([24,36,48]))); body=MeshBody(MeshShape(tri),bounces=1); L=looks3(asp); f=[field(body,L,g,rule)[:,0,:2] for rule in (False,True)]
    parts=[((a*INCH,b*INCH),h*INCH) for a,b,h in places]
    o,n,t=(db(v)-ex for v in (*f,f[1]+missing(body,tri,L,g,parts)[:,None])); total['trial'].append(np.abs(t)); total['old'].append(np.abs(o)); total['new'].append(np.abs(n)); done+=1; kept.append((told,g,ex,o+ex,n+ex,t+ex))
    for name,some in sector.items():
        for k,pol in ((1,'HH'),(0,'VV')):
            a,b=np.abs(o[some,k]).mean(),np.abs(n[some,k]).mean(); better+=a-b>1.5
            if b-a>1.5: worse+=1; print(f'  worse in {name:7s} {pol}: {a:4.1f} -> {b:4.1f} dB off on average; {g:.2f} GHz, {told}',flush=True)
if len(sys.argv)>5: np.savez(sys.argv[5],told=[v[0] for v in kept],ghz=[v[1] for v in kept],exact=[v[2] for v in kept],old=[v[3] for v in kept],new=[v[4] for v in kept],trial=[v[5] for v in kept],looks=asp)
print(f'=== seed {seed}: {done} bodies, sectors better by more than 1.5 dB {better}, worse {worse} of {8*done}')
for k,pol in ((1,'HH'),(0,'VV')): print(f'   {pol}: '+' | '.join(f'{name}: '+' -> '.join(f'{np.mean([v[some,k].mean() for v in total[w]]):4.1f} dB {100*np.mean([np.mean(v[some,k]<=3) for v in total[w]]):3.0f}%' for w in total) for name,some in sector.items()))
for many in (1,2,3,4):
    of=[i for i,v in enumerate(kept) if v[0].count(',')==many]
    if of: print(f'   {many} small feature(s), {len(of):3d} bodies, average dB off, 0-10 and 10-30: '+' | '.join(f'{pol} '+', '.join(f'{np.mean([total["old"][i][some,k].mean() for i in of]):4.1f} -> {np.mean([total["new"][i][some,k].mean() for i in of]):4.1f} -> {np.mean([total["trial"][i][some,k].mean() for i in of]):4.1f}' for some in (sector['0-10'],sector['10-30'])) for k,pol in ((1,'HH'),(0,'VV'))))
