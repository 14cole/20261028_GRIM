"""Independent comparison, replay of both mesh gates and positive controls."""
import csv
from launch import *
from ghost_backend.runs.quality import evaluate_mesh_convergence
sys.path.insert(0,str(root.parent/'reference'))
from mirror import mirror, order
def db(z):return 20*np.log10(np.maximum(abs(z),1e-300))
channels=['VV','HH']
def write(path,rows):
    with path.open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=rows[0].keys(),lineterminator='\n')
        writer.writeheader()
        for row in rows:writer.writerow({k:f'{v:.10g}' if isinstance(v,float) else v for k,v in row.items()})
def pair(p,i,m):
    return np.load(p/f'{i}_feature_{m}.npz')['z']-np.load(p/f'{i}_plain_{m}.npz')['z']
class Replay:
    def __init__(self,p):
        self.p=p;self.meta=json.loads((p/'decision.json').read_text())
        self.n=len(looks)
        self.r,self.k,self.x=[np.load(p/'fit0.npz')[key] for key in ('r','k','x')]
        self.a=[np.load(p/f'fit{i}.npz')['a'] for i in range(2)]
        self.d=np.stack([pair(p,i,'b') for i in range(4)])
        self.f0=pair(p,0,'f')
        self.fine=np.stack([pair(p,i,'f') for i in range(4)]) if all((p/f'{i}_{j}_f.npz').exists() for i in range(4) for j in ('plain','feature')) else None
        case=profiles[self.meta['name']]
        self.ref=wave*mirror(looks,*case)
        ref2=wave*mirror(looks,*case,n=order(case[0])+14)
        assert np.max(abs(db(self.ref)-db(ref2)))<.01 and abs(self.ref-ref2).max()<abs(self.ref).max()*1.e-4
    def fit(self,d):
        z,e=map(np.array,zip(*(ft.endless_skin(d[:,i],self.r,self.k,self.x,self.a[i]) for i in range(2))))
        z[:,self.x==0]=z[:,self.x==0].mean(axis=0)
        m=np.linalg.norm(e[:,self.n:],axis=1)/np.maximum(np.linalg.norm(z[:,self.n:],axis=1),1.e-300)
        return z[:,:self.n],m
    def gate(self,z,y):
        def rows(q):return {'samples':ft._rows(10,looks,q,dict(residual_norm_max=0.,backward_error_max=0.))}
        policy={k:v for k,v in self.meta['policy'].items() if k not in ['fine_factor','db_floor_relative']}
        return [evaluate_mesh_convergence(rows(t),rows(u),**policy) for t,u in zip(z,y)]
    def compare(self,d=None):
        if d is None:d=self.d
        z,miss=self.fit(d)
        short,_=self.fit(d+(self.f0-d[0]))
        tests=[('shortcut',short)]
        if self.fine is not None:tests.append(('full',self.fit(self.fine)[0]))
        out=[]
        for how,v in tests:
            gates=self.gate(z,v)
            for i,pol in enumerate(channels):
                g=gates[i]
                out.append(dict(case=self.p.name,check=how,pol=pol,misfit=miss[i],threshold=self.meta['threshold'],mesh_pass=g['passed'],max_db=g['max_abs_db'],rms_db=g['rms_db'],max_complex_pct=100*abs(z[i]-v[i]).max()/abs(z[i]).max(),max_phase=g.get('phase_max_deg','')))
        return z,tests,out
    def score(self):
        z,checks,gates=self.compare()
        if self.meta['accepted']:
            assert abs(z-np.load(self.p/'published.npz')['z']).max()<1.e-13
            assert abs(max(g['max_db'] for g in gates[:2])-self.meta['change'])<1.e-10
        rows=[]
        for method,y in [('published' if self.meta['accepted'] else 'unpublished',z)]+checks:
            for i,pol in enumerate(channels):
                rr=self.ref[i];mx=max(abs(rr))
                for t,ref,obs in zip(looks,rr,y[i]):
                    if abs(ref)<mx*1.e-12:
                        assert abs(obs)<mx*1.e-12
                        continue
                    rows.append(dict(case=self.p.name,fit=method,pol=pol,angle=t,observed_dbsm=db(np.sqrt(4*np.pi)*obs),reference_dbsm=db(np.sqrt(4*np.pi)*ref),error_db=db(obs/ref),depth_db=-db(ref/mx),mag_pct=100*abs(abs(obs)-abs(ref))/mx,complex_pct=100*abs(obs-ref)/mx,phase_deg=np.angle(obs/ref,deg=True)))
        return rows,gates
    def faults(self):
        out=[]
        for plate in (3,0):
            for t in (45.,85.):
                j=int(np.where(looks==t)[0][0])
                h=1
                y=self.fit(self.d)[0][h,j]
                u=np.zeros_like(self.d);u[plate,h,self.x==t]=1
                w=self.fit(u)[0][h,j]
                perturb=(10**(.2)-1)*y/w
                zz,tests,gates=self.compare(self.d+u*perturb)
                ref=self.ref[h,j];peak=abs(self.ref[h]).max()
                assert abs(db(zz[h,j]/y)-4)<1e-9 and db(zz[h,j]/ref)>3
                for g in gates:
                    if g['pol']=='HH':
                        out.append(dict(plate=plate,angle=t,delta_m=abs(perturb),injected_db=db(zz[h,j]/y),error_db=db(zz[h,j]/ref),depth_db=-db(ref/peak),mag_pct=100*abs(abs(zz[h,j])-abs(ref))/peak,**g))
        return out
def main(save=False):
    rows=[];gates=[];fault=[]
    for p in sorted((root/'runs').glob('*')):
        if not (p/'decision.json').exists() or not (p/'fit1.npz').exists():continue
        r=Replay(p)
        rr,gg=r.score();rows+=rr;gates+=gg
        print(p.name,'accepted',r.meta['accepted'])
        for g in gg:print('   {check:9} {pol} pass {mesh_pass} max {max_db:.6f} dB, complex {max_complex_pct:.5f}%'.format(**g))
        for method in ('published','unpublished','full'):
            for pol in channels:
                x=[a for a in rr if a['pol']==pol and a['fit']==method]
                if not x:continue
                for depth in (20,30,40,600):
                    trial=[a for a in x if a['depth_db']<=depth]
                    if not trial:continue
                    worst=max(trial,key=lambda a:abs(a['error_db']))
                    print(f'    {depth:3} dB {sum(abs(a["error_db"])>3 for a in trial)}/{len(trial)} misses','{fit:11} {pol} at {angle:5g} {error_db:+.5f} dB {depth_db:.3f} down {mag_pct:.5g}% of peak'.format(**worst))
        if p.name=='metal_16_meters':
            fault=r.faults()
            for g in fault:print('   planted plate {plate} HH {angle:g} {check} mesh passed {mesh_pass}, {max_db:.6f} dB, truth error {error_db:.4f} dB'.format(**g))
    if save:
        for name,data in [('points',rows),('gates',gates),('faults',fault)]:
            if data:write(root/(name+'.csv'),data)
if __name__=='__main__':main('--save' in sys.argv)
