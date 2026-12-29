from blind import *
def field(r,pol):
    return np.array([t['rcs_amp_real']+1j*t['rcs_amp_imag'] for t in r['co_solved_samples'][pol]])
def ref(name,te,pre='b'):
    if name=='thin':
        x=np.load('volume/thin-sub-%d-0.0015.npz'%te)['out']
    else:
        x=np.load(f'volume/{name}-{te}-0.0015.npy')
    return -np.sqrt(2*k)*(1+1j)*(x.T.ravel() if pre=='b' else x.diagonal())
def report(tag,name,pre):
    d=read(tag)
    if 'error' in d: return
    for te,pol in enumerate(['HH','VV']):
        a=field(d['result'],pol)
        b=ref(name,te,pre)
        diff=abs(a-b)
        z=abs(b)
        ix=diff.argmax()
        print(tag,pol,'peak,local(>10%),all %,argmax',*(round(100*v,4) for v in (diff.max()/z.max(),(diff/z)[z>.1*z.max()].max(),(diff/z).max())),ix,a[ix],b[ix])
if __name__=='__main__':
    for name in models:
        for pre in ('b','m'):
            report(pre+name,name,pre)
