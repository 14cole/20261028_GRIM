from compare import *
import sys
def slabref(h):
    cases['thin']=[(3,0,3,0,loop(.06,.00025025))]
    outputs=[]
    for eps in [2,1]:
        media[3]=(eps,1)
        outputs.append(fem('thin',1,h))
    np.savez(f'volume/slab{h}.npz',total=outputs[0],empty=outputs[1])
    return -np.sqrt(2*k)*(1+1j)*(outputs[0]-outputs[1]).diagonal()
def solve():
    for h in ([.003,.0015,.001] if 'extended' in sys.argv else [.0015]):
        b=slabref(h)
        print('FEM',h,b,20*np.log10(abs(b)/(2*np.sqrt(k))),flush=True)
    for n,q,fn in [(-156,1,survey),(-156,1/.0254,survey),(-156,1,cert),(-64,1,survey),(-300,1,survey),(-800,1,survey)]:
        r=run(f'slab{n}{q==1}{fn.__name__}',geo(strip,n,scale=q,surf={5:f'thin_dielectric {q*.0005005} 3'}),fn,units='meters' if q==1 else 'inches')
        if r:
            a=field(r,'VV')
            print('VV',n,a,20*np.log10(abs(a)/(2*np.sqrt(k))),'peak',abs(a-b)/abs(b).max(),'local',abs(a/b-1),r['metadata']['warnings'])
if __name__=='__main__': solve()
