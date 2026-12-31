"""Retain both numerical controls, paired complex changes and held-site errors."""
from audit19 import *

def geometry_steps(c):
    data=[]
    for run in RUNS:
        a,b=[c[run+k] for k in GRIDS]
        four=np.ptp(np.stack([db(z['amp'][[0,2]]) for z in [a,b]]),axis=(0,1))
        five=[np.ptp(db(z['amp']),axis=0) for z in [a,b]]
        def put(test,i,j,x,y,origin,z0,z1):
            q=fields.table(x,y,four)
            q.rename(columns={'control_range_dB':'four_range_dB'},inplace=True)
            q['run']=run
            q['case']=run[0]
            q['GHz']=float(run[1])
            q['region']=np.where(q.el_deg==0,'broadside','oblique')
            q['test']=test
            q['method']=CHOICES[j]
            q['first_method']=CHOICES[i]
            q['first_grid']=str(z0['grid'])
            q['second_grid']=str(z1['grid'])
            q['a_five_range_dB']=five[0].ravel()
            q['b_five_range_dB']=five[1].ravel()
            q['ordinary_step_dB']=origin.ravel()
            for k,t in [('3',3.),('half',.5)]:
                q['gain_'+k]=(abs(q.ordinary_step_dB)>t)&(q.abs_dB<=t)
                q['loss_'+k]=(abs(q.ordinary_step_dB)<=t)&(q.abs_dB>t)
            for kind,field in [('first',x),('second',y)]:
                q[kind+'_real_m']=field.real.ravel()
                q[kind+'_imag_m']=field.imag.ravel()
            q['step_mm']=1000*abs(x-y).ravel()
            for h in ['inner','held','fin','near','far','surface']:
                q['first_'+h]=tile(z0[h][i]).ravel()
                q['second_'+h]=tile(z1[h][j]).ravel()
            q['body_down']=q.second_held<q.first_held
            q['fin_down']=q.second_fin<q.first_fin
            q['tip_down']=q.second_far<q.first_far
            q['inside_down']=q.body_down&q.fin_down
            def norm(r):return np.linalg.norm(r,axis=0)
            r0=z0['binned'][i]
            r1=z1['binned'][j]
            q['root_relative']=tile(norm(r1-r0)/norm(r0)).ravel()
            q['root_over10']=q.root_relative>.1
            q['root_silent']=q.root_over10&~q.over_half
            data.append(q)
        step=db(b['amp'][0])-db(a['amp'][0])
        for i in range(5):
            put('grid',i,i,a['amp'][i],b['amp'][i],step,a,b)
            if i:
                for k,z in zip(GRIDS,[a,b]):
                    put('fit_'+k,0,i,z['amp'][0],z['amp'][i],np.zeros_like(step),z,z)
        put('ordinary_to_fit',0,2,a['amp'][0],b['amp'][2],step,a,b)
        for kind in ('bare','increment'):
            u,v=[tile(z['bare']) if kind=='bare' else z['amp'][0]-tile(z['bare']) for z in [a,b]]
            put(kind,0,0,u,v,db(v)-db(u),a,b)
    return pd.concat(data,ignore_index=True)

def counts(q,by):
    def rms(a):return np.sqrt(np.mean(a**2))
    agg=dict(n=('pol','size'),max_dB=('abs_dB','max'),median_dB=('abs_dB','median'),
             max_mm=('step_mm','max'),max_four_dB=('four_range_dB','max'),median_root=('root_relative','median'),
             max_root=('root_relative','max'),worst_held=('second_held','max'),worst_fin=('second_fin','max'),
             rms_held=('second_held',rms),rms_fin=('second_fin',rms),rms_tip=('second_far',rms))
    for k in ('over3 over_half gain_3 loss_3 gain_half loss_half body_down fin_down tip_down inside_down root_over10 root_silent').split():
        agg[k]=(k,'sum')
    return q.groupby(['run','test','method']+by,sort=False).agg(**agg).reset_index()

def summary(c):
    data=[]
    for run in RUNS:
        a,b=[c[run+k] for k in GRIDS]
        u=rows()
        u['run']=run
        u['case']=run[0]
        u['GHz']=float(run[1])
        for k,z in [('a',a),('b',b)]:
            for v,name in enumerate(CHOICES):
                u[k+'_'+name+'_dBsm']=db(z['amp'][v]).ravel()
            u[k+'_five_dB']=np.ptp(db(z['amp']),axis=0).ravel()
        u['region']=np.where(u.el_deg==0,'broadside','oblique')
        u['depth_dB']=u.groupby(['el_deg','pol']).b_plain_dBsm.transform('max')-u.b_plain_dBsm
        u['bin_dB']=10*(u.depth_dB//10).astype(int)
        u['four_range_dB']=np.ptp(u[['a_plain_dBsm','b_plain_dBsm','a_w1_dBsm','b_w1_dBsm']].values,axis=1)
        u['ten_range_dB']=np.ptp(np.stack([db(z['amp']) for z in (a,b)]),axis=(0,1)).ravel()
        u['four_close']=u.four_range_dB<=.5
        u['four_over3']=u.four_range_dB>3.
        u['ten_over3']=u.ten_range_dB>3.
        data.append(u)
    return pd.concat(data,ignore_index=True)
