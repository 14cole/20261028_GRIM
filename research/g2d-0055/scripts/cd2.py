import numpy as np,glob,json
W={'base':0,'trial2':0};n=0
for d in sorted(glob.glob('D-*.npy')):
    k=d[2:-4];G=np.load(d);o=[]
    for a in W:
        try:F=np.load(f'F-{a}-{k}-compressed.npy')
        except OSError:o.append(None);continue
        o.append((abs(F-G).max(0)/abs(G).max(0)).max());dd=abs(20*np.log10(abs(F)/abs(G))).max(),abs(np.angle(F/G,deg=True)).max()
    if None not in o:n+=1;W={a:max(W[a],x) for a,x in zip(W,o)};print(k,'%.1e %.1e'%tuple(o),'dB %.1e deg %.1e'%dd)
print(n,W)
def e(F,G):return '%.1e %.1e'%tuple(abs(F-G).max(0)/abs(G).max(0)),'dB %.1e deg %.1e'%(abs(20*np.log10(abs(F)/abs(G))).max(),abs(np.angle(F/G,deg=True)).max())
for c in('insert','loose','strips','foil','whorl','ember','nestle'):
    b,t=[np.load(f'X-automatic1-{a}-{c}.npy') for a in('base','trial2')];print(c,'arms',*e(t,b))
for c in('insert-16.0-2.5','loose-14.0-2.5','nestle-11.0-2.5'):
    for a in('base','trial2'):print(c,a,*e(np.load(f"X-automatic1-{a}-{c.split('-')[0]}.npy"),np.load(f'D-{c}.npy')))
