# complex field against dense, each channel relative to its own peak, plus dB and phase over all 361 angles
import numpy as np,os
for c in('insert-16.0-2.5','loose-14.0-2.5','strips-22.0-4.0','foil-14.0-1.0','whorl-17.0-2.5','ember-8.2-2.0','nestle-11.0-2.5','sliver-4.2-2.0','onion-5.2-2.0','comb-11.5-3.0','disc-4.1-2.0'):
    if not os.path.exists(f'D-{c}.npy'):continue
    G=np.load(f'D-{c}.npy')
    for a in('base','rev','third'):
        p=f"X-automatic1-{a}-{c.split('-')[0]}.npy"
        if os.path.exists(p):
            F=np.load(p);e=abs(F-G).max(0)/abs(G).max(0);print(f'{c:16} {a:5} {G.shape}',*('%.1e'%x for x in e),'MISS' if e.max()>1e-10 else '','dB %.1e deg %.1e'%(abs(20*np.log10(abs(F)/abs(G))).max(),abs(np.angle(F/G,deg=True)).max()))
