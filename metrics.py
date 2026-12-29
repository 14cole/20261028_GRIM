from compare import *
from roundbody import *
def b3(name,a):
    p=profile(name,12 if name=='ogive' else 1)
    f=born(p,a,16)
    if name=='shell': f-=born(p*[.8,.6],a,16)
    return f/np.sqrt(4*pi)
def estimate(name,delta,n):
    tag=f'{name}_{delta}_{n}'
    if not Path('raw/'+tag+'.json.gz').exists(): return
    doc=read(tag)
    if 'error' in doc:
        print(tag,doc['error'][:120])
        return
    r=doc['result']
    m=r['metadata']
    b=np.array([b3(name,a)*delta for a in angles])
    for pol in ('HH','VV'):
        a=field(r,pol)
        e=abs(a-b)
        ix=e.argmax()
        print(tag,pol,'elements',m['per_frequency'][0]['mesh_elements_total'],'warning',m.get('warnings'),'peak%,local%,at',e.max()/abs(b).max()*100,(e/abs(b)).max()*100,angles[ix],a[ix],b[ix])
if __name__=='__main__':
    for name in ['flat','cone','ogive','shell']:
        for delta in [.01,.001,.0001]:
            for n in [0,-80,-200]:
                estimate(name,delta,n)
    for name in ['sheet1','sheet2','sheet3','sheet4']:
        a=field(read('b'+name)['result'],'VV')
        b=-np.sqrt(2*k)*(1+1j)*np.load(f'volume/grading-{name}-0.0015.npy').T.ravel()
        print(name,'graded FEM',abs(a-b).max()/abs(b).max())
    a=np.array([t['rcs_amp_real']+1j*t['rcs_amp_imag'] for t in read('touchHH')['result']['samples']])
    b=ref('touch',0,'m')
    print('touchHH',a,b,abs(a-b).max()/abs(b).max())
