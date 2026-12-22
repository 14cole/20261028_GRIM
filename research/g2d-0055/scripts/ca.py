import numpy as np
def e(F,G):return '%.1e %.1e'%tuple(abs(F-G).max(0)/abs(G).max(0)),'dB %.1e deg %.1e'%(abs(20*np.log10(abs(F)/abs(G))).max(),abs(np.angle(F/G,deg=True)).max())
for c in('insert','loose','strips','foil','whorl','ember'):
    b,t=[np.load(f'X-automatic1-{a}-{c}.npy') for a in('base','trial')];print(c,'arms',*e(t,b))
    # base files were later overwritten by auto3 for all but insert
G=np.load('D-insert-16.0-2.5.npy')
for a in('base','trial'):print('insert12.6k',a,*e(np.load(f'X-automatic1-{a}-insert.npy'),G))
G=np.load('D-loose-14.0-2.5.npy');print('loose12.5k trial',*e(np.load('X-automatic1-trial-loose.npy'),G))
G=np.load('D-nestle-11.0-2.5.npy')
for a in('base','trial'):print('nestle19k',a,*e(np.load(f'F-{a}-nestle-11.0-2.5-compressed.npy'),G))
