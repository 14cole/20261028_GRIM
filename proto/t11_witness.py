"""Replay every survivor on independent witnesses. Inputs from prior commits."""
from t11 import *
import csv
def gamma(z,ref):
    return 20*np.log10(np.maximum(1e-15,abs((z-ref)/(z+ref))))
def stack(t,e,m):
    return [c.LoadedLayer(t*.0254,False,0,c.ConstantMaterial(e,m),None)]
def core(name):
    raw=list(csv.DictReader(open('cases/t4.csv')))
    for row in raw[::15]:
        t,e,m=float(row['d_inches']),complex(row['eps']),complex(row['mu'])
        f,angle,pol=float(row['fGHz']),float(row['angle']),row['pol'].lower()
        d,a,b=1.03,.93,1.08
        layers=stack(t/d,e/a,m/b)
        if name=='interp_complex_many':
            layers[0].table_0deg=c.MaterialTable([f-1,f+1],[e/a-.01,e/a+.01],[m/b-.01,m/b+.01])
        ref=c.ambient_wave_impedance(angle,pol)
        if name=='cascade_input_impedance':
            z=c.cascade_input_impedance(f,angle,layers,pol,0j,d,a,b)
            got=gamma(z,ref)
        elif name=='cascade_abcd':
            a1,b1,c1,d1=c.cascade_abcd(f,angle,layers,pol,d,a,b)
            got=gamma(b1/d1,ref)
        elif name=='compute_stack_impedance_many':
            if angle:continue
            z=c.compute_stack_impedance_many([f],layers,'pec',d,a,b)[0]
            got=gamma(z,ref)
        else:got=c.compute_angle_metrics_many([f],angle,layers,pol,d,a,b)['metal_loss_db'][0]
        yield (row['material'],angle,pol),float(row['exact_db']),got
    if name=='cascade_abcd':
        p=np.load('cases/t5pub_plates.npz')
        f,theta,materials,g=p['f'],p['angle'],p['materials1'],p['te1']
        for i in (0,39,80):
            for k in (0,117,354):
                layers=[c.LoadedLayer(.0025,False,0,c.ConstantMaterial(e,1.),None) for e in materials[:,k]]
                _,b,_,d=c.cascade_abcd(f[k],theta[i],layers,'te')
                z=c.ambient_wave_impedance(theta[i],'te')
                yield ('DL',i,k),20*np.log10(abs(g[i,k])),gamma(b/d,z)
def mix(name):
    for j in json.load(open('cases/t11.json')):
        cols=lambda k:[[complex(z)] for z in j[k]]
        x=j['x']
        tab=c.combine_mix([j['f']],cols('e'),cols('m'),[1-x,x],j['key'])
        got=c.compute_angle_metrics_many([j['f']],0.,stack(j['t'],tab.eps_r[0],tab.mu_r[0]),'te')['metal_loss_db'][0]
        yield (j['key'],j['f'],j['t']),j['db'],got
def search(name):
    from ibc import worst_case as w
    for j in json.load(open('cases/t2.json')):
        if j.get('independent'):continue
        layers=[]
        if j['R']:layers.append(c.LoadedLayer(0,False,0,None,None,True,j['R']))
        for t,e,m,l in j['layers']:layers.extend(stack(t,e*(1-1j*l),m*(1-1j*l)))
        cfg=c.UncertaintyConfig(True,*[100*x for x in j['tol']])
        box=w.SharedBox(j['GHz'],layers,cfg)
        got=w.highest(w.Scattering(j['GHz'],[0.],'te',box),range(len(j['GHz'])),box.starts)[0].max()
        yield j['name'],j['lower'],got
def grid(name):
    from ibc import inverse_grid as ig,inverse_kernel as ik
    for j in json.load(open('cases/t11.json')):
        if j['key']!='linear':continue
        val=lambda k:(1-j['x'])*complex(j[k][0])+j['x']*complex(j[k][1])
        ls=stack(j['t'],val('e'),val('m'))
        conf=c.LayerConfig(j['t']/1.06,False,'','',0)
        f=[j['f']]
        fn=lambda pol,theta,e,m:c.prepare_layer_wave_terms_many(f,theta,ls,pol,e,m)
        obj=ik.InverseGridKernel(ig.DesignGrid([conf]),f,[0.],['te'],[(1.06,1.,1.)],fn)
        _,got=obj.block_reflection(0,lambda:None)
        yield (j['f'],j['t']),j['db'],np.asarray(got).ravel()[0]
def row(name):
    from ibc import impedance_rows as ir
    lo,hi=2.,32.
    ls=stack(.51,4-.025j,1.)
    rows=ir.refine_stack_rows([lo,hi],ls)
    f=np.linspace(lo,hi,3201)
    g=gamma(np.interp(f,rows.frequencies,rows.impedance),c.ETA0)
    e=4-.025j
    z=1j/np.sqrt(e)*np.tan(2*np.pi*f*1e9*.51*.0254/299792458*np.sqrt(e))
    for x,expect,got in zip(f,gamma(z,1.),g):yield x,expect,got
from functools import lru_cache
@lru_cache(None)
def catalogue(group):return list(mutations(group))
def check(group,index):
    module,line,name,old,new,owner,attr,target=catalogue(group)[index]
    fn=globals()[group]
    original=getattr(owner,attr)
    try:
        clean=list(fn(name))
        setattr(owner,attr,target)
        dirty=list(fn(name))
        pairs=[(abs(a-b),key,ref,a,b) for (key,ref,a),(_,_,b) in zip(clean,dirty)]
        delta,key,ref,a,b=max(pairs,key=lambda x:x[0])
        return dict(group=group,index=index,line=line,name=name,witness=key,reference=float(ref),before=float(a),after=float(b),delta=float(delta))
    finally:setattr(owner,attr,original)
if __name__=='__main__':
    for filename in sys.argv[1:]:
        for line in Path(filename).read_text().splitlines():
            if not line.startswith('{'):continue
            j=json.loads(line)
            if not j['killed']:
                try:print(json.dumps(check(j['group'],j['index'])),flush=True)
                except Exception as exc:print(j['group'],j['index'],repr(exc),flush=True)
