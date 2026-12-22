import numpy as np,glob,os
for b in sorted(glob.glob('F-base-*.npy')):
    t=b.replace('F-base','F-trial')
    if not os.path.exists(t): continue
    x,y=np.load(b),np.load(t)
    if x.shape!=y.shape: print(b,'shape');continue
    e=[np.abs(x[:,i]-y[:,i]).max()/np.abs(x[:,i]).max() for i in range(2)]
    db=np.abs(20*np.log10(np.abs(y)/np.abs(x))).max(0); ph=np.abs(np.angle(y/x,deg=True)).max(0)
    print(b[7:-4],'peak-rel %.1e %.1e'%tuple(e),'dB %.1e %.1e'%tuple(db),'deg %.1e %.1e'%tuple(ph))
