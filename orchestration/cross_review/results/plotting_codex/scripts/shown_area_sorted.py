import numpy as np, sys
a,b=(dict(np.load(f,allow_pickle=True)) for f in sys.argv[1:3])
ka={int(n):i for i,n in enumerate(a['number'])}; kb={int(n):i for i,n in enumerate(b['number'])}; both=sorted(set(ka)&set(kb)); ia=[ka[n] for n in both]; ib=[kb[n] for n in both]
import re
jit=np.array([float((re.search(r'jitter ([0-9.]+)',t) or [0,'0'])[1]) for t in b['text'][ib]])
az=np.array([len(re.search(r'az steps \[([^\]]*)\]',t)[1].split(',')) for t in b['text'][ib]]); f=np.array([len(re.search(r'f steps \[([^\]]*)\]',t)[1].split(',')) for t in b['text'][ib]])
w=np.maximum(b['wider'][ib],b['longer'][ib]); print(len(both),'sweeps; one azimuth and one frequency step:',int(((az==1)&(f==1)).sum()))
for name,k in (('all',w>0),('area as the coarsest part supports it, within 15%',w<1.15),('area wider than that by 15% or more',w>=1.15),('  of these with jitter up to 0.10',(w>=1.15)&(jit<=.1)),('  of these with jitter above 0.10',(w>=1.15)&(jit>.1))):
    if not k.any(): print(name,0); continue
    x,y,c=a['shown'][ia][k],b['shown'][ib][k],b['coarse'][ib][k]; print(f'{name}: {int(k.sum())} sweeps, above -12 dB {int((x>-12).sum())} -> {int((y>-12).sum())}, inside the coarsest part\'s area {int((c>-12).sum())}; above -20 dB {int((x>-20).sum())} -> {int((y>-20).sum())}, {int((c>-20).sum())}; median {np.median(x):.1f} -> {np.median(y):.1f}, {np.median(c):.1f}; 3 dB worse {np.mean(y-x>3):.0%}')
for i in np.argsort(-b['shown'][ib])[:8]: print(f"   {a['shown'][ia][i]:.1f} -> {b['shown'][ib][i]:.1f}, coarse area {b['coarse'][ib][i]:.1f}; shown {b['wider'][ib][i]:.2f} x across, {b['longer'][ib][i]:.2f} x along; {b['text'][ib][i][:150]}")
