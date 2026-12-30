"""Signed differences against analytic spheres, the same polygon, and the ideal round cylinder."""
from geometry import *
from axes import *
import pandas as pd
import sys
styles=['whole','matched','split','shift','mixed','fine','remove','pairs','rings','union','flip']
parts=[];costs=[];lengths=[]
def table(title,case,f,ref,spread,fields):
    a,p=np.meshgrid(AZ,['VV','HH'],indexing='ij')
    d=np.broadcast_to(ref,a.shape)
    delta=np.broadcast_to(spread,a.shape)
    depth=d.max(axis=0)-d
    row=pd.DataFrame(dict(study=title,case=case,GHz=f,az_deg=a.ravel(),el_deg=0.,pol=p.ravel(),
                  ref_dBsm=d.ravel(),depth_dB=depth.ravel(),depth_from_dB=10*(depth.ravel()//10),
                  spread_dB=delta.ravel(),screened=delta.ravel()<=.5))
    for label,z in fields.items():
        x=np.broadcast_to(z,a.shape)
        row[label+'_dBsm']=x.ravel()
        row[label+'_dB']=(x-d).ravel()
    parts.append(row)
def get(name):
    with np.load(HERE/(name+'.npz')) as d:
        costs.append(dict(job=name,**{k:d[k].item() for k in ['cpu_s','wall_s','peak_MiB','panels','order']}))
        return {k:d[k] for k in d}

def spheres():
    for s in pd.read_csv(HERE/'series.csv').itertuples():
        out=dict(scalar=s.scalar_dBsm)
        for n in (16,32):
            a=get(f'sphere_{s.name}_{n}_{s.GHz}')
            out['panels'+str(n)]=db(sweep(a['amp']))
        table('sphere',s.name,s.GHz,s.series_dBsm,s.series_check_dB,out)
    for i in (1,2):
        for f in FS:
            a=get(f'ibc_{i}_{f}')
            table('ibc','Z'+str(i),f,db(a['ref']),a['check_dB'],dict(ghost=db(sweep(a['amp']))))
def walls():
    for name,(r,w,n,labels) in CASES.items():
        levels={}
        for style in styles:
            with np.load(HERE/f'po_{style}.npz') as d:
                rec=lambda k:d[name+'_'+k]
                levels[style]=db(rec('amp'))
                costs.append(dict(job=name+'_'+style,**{k:rec(k).item() for k in
                        ['cpu_s','wall_s','peak_MiB','triangles','solids']}))
                for j,f in enumerate(FS):
                    lengths.append(dict(case=name,style=style,GHz=f,triangles=int(rec('triangles')),
                        front=rec('length')[0,j],front_expected_pair=rec('length')[1,j],
                        rear=rec('length')[2,j],rear_expected_pair=rec('length')[3,j]))
        for j,f in enumerate(FS):
            out={k:v[:,j] for k,v in levels.items()}
            table('polygon',name,f,out['whole'],np.abs(out['whole']-out['split']),out)
            table('union',name,f,out['union'],np.abs(out['union']-out['flip']),
                    {k:out[k] for k in ['mixed','flip','rings','remove','pairs']})
            if f in WALL_FS:
                z=[db(sweep(get(f'wall_{name}_{f}_{n}')['amp'])) for n in (10,16)]
                table('cylinder',name,f,z[1],abs(z[0]-z[1]),dict(coarse=z[0],**out))
def summarize():
    stats=[]
    all_frames=pd.concat(parts,ignore_index=True)
    for title,a in all_frames.groupby('study',sort=False):
        d=a.dropna(axis=1,how='all').reset_index(drop=True)
        d.to_csv(HERE/f'{title}_levels.csv',index=False)
        base={'sphere':'scalar','ibc':'ghost','polygon':'mixed','cylinder':'mixed','union':'mixed'}[title]
        for col in d:
            if not col.endswith('_dBsm') or col=='ref_dBsm':continue
            name=col[:-5]
            e=d[name+'_dB'].abs()
            b=d[base+'_dB'].abs()
            rows=d[['study','case','GHz','pol','depth_from_dB','screened']].assign(
                    method=name,abs_dB=e,over3=e>3,over_half=e>.5,gain=(e<=3)&(b>3),
                    loss=(e>3)&(b<=3),worse=e>b+1.e-6)
            stats.append(rows.assign(scope='all'))
            stats.append(rows[rows.screened].assign(scope='screened'))
    n=pd.concat(stats,ignore_index=True)
    for key,cols in [('totals',[]),('cases',['case']),('cuts',['case','GHz','pol']),('depth',['depth_from_dB','pol'])]:
        data=n.groupby(['study','scope','method']+cols,as_index=False).agg(
            n=('abs_dB','size'),over3=('over3','sum'),over_half=('over_half','sum'),
            gain=('gain','sum'),loss=('loss','sum'),worse=('worse','sum'),
            median_abs_dB=('abs_dB','median'),max_abs_dB=('abs_dB','max'))
        data.to_csv(HERE/(key+'.csv'),index=False)
        if key=='totals':print(data.round(4).to_string(index=False))
    pd.DataFrame(costs).to_csv(HERE/'cost.csv',index=False)
    pd.DataFrame(lengths).to_csv(HERE/'lengths.csv',index=False)
if __name__=='__main__':
    if len(sys.argv)==1 or 'spheres' in sys.argv:spheres()
    if len(sys.argv)==1 or 'walls' in sys.argv:walls()
    summarize()
