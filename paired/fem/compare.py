"""Compare the independent aperture calculations. No GHOST calls."""
from collect import *
def score(z,y):
    return np.stack([np.max(abs(z-y),axis=1)/np.max(abs(y),axis=1)*100,np.max(abs(20*np.log10(abs(z/y))),axis=1),np.max(abs(z/y-1),axis=1)],axis=1)
def compare():
    results=[]
    for t,f in jobs:
        p=here.parent/f'boundary/{t}_{f:g}_320.npy'
        if not p.exists():p=here.parent/f'boundary/{t}_{f:g}_160.npy'
        b=np.load(p)
        s=np.load(filename((t,f),64))
        d=score(s['filled'],b[0])
        results.append(d)
        print(t,f,p.name,'filled',d.ravel())
    print('maximum % complex peak, dB, relative local',np.max(results,axis=0))
    s=np.load(path/'A_3_64_half.npz')
    b=np.load(here.parent/'boundary/dense_A_3_320.npy')
    print('A3 dense',score(s['filled'],b[0]))
    for tag in 'ADE':
        d=np.load(path/f'{tag}_3_64_rotate.npz')
        s=np.load(path/f'{tag}_3_64.npz')
        print(tag,'plain HH,VV vs rotated',score(s['plain'],d['plain']))
        print(tag,'filled HH,VV vs rotated',score(s['filled'],d['filled']))
if __name__=='__main__':compare()
