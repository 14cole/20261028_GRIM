from pathlib import Path
import numpy as np

HERE=Path(__file__).resolve().parent
C=299792458.
EPS=2.6; MU=1.12
ANGLES=np.arange(0.,360.,2.)

def rectangle(w,h,degrees,origin):
    t=np.deg2rad(degrees); A=np.array([[np.cos(t),-np.sin(t)],[np.sin(t),np.cos(t)]])
    return np.array([[-w,-h],[w,-h],[w,h],[-w,h]])@A.T/2+origin
OUTER=rectangle(.067,.041,14.,[.003,-.002]); CORE=rectangle(.032,.019,-7.,[.004,-.0034]); FREQ0=C/2*np.hypot(1/.032,1/.019)/np.sqrt(EPS*MU)*1e-9
FREQ=dict(core=FREQ0,minus=FREQ0*.9975,plus=FREQ0*1.0025,outer7=C/2*np.hypot(7/.067,1/.041)*1e-9)

def subdiv(poly,mid,depth):
    t=np.arange(mid)/mid; near=.5**np.arange(1,depth+1)/mid;t=np.unique(np.r_[t,near,1-near]);
    return np.vstack([a+t[:,None]*(b-a) for a,b in zip(poly,np.roll(poly,-1,axis=0))])

def geometry(outer,core,n):
    ll=['Title: Rotated core exact mode']
    for loop,ty in [(outer,3),(core,4)]:
        ll.extend([f'Segment: region {ty}',f'properties: {ty} {n} 0 1 0']);v=loop[::-1]
        for a,b in zip(v,np.roll(v,-1,axis=0)):ll.append(' '.join(format(x,'.17g') for x in (*a,*b)))
    return '\n'.join(ll+['IBCS_Resistances:','','Dielectrics:',f'1 {EPS} 0 {MU} 0',''])

def policy(t):return dict(complex_max_limit=t,complex_rms_limit=t/2,rms_limit_db=20*t,max_abs_limit_db=100*t,phase_rms_limit_deg=200*t,phase_max_limit_deg=1000*t)

def samples(result):
    fields={'angles':ANGLES};md=result['metadata'];
    for ch,pol in [('VV','TE'),('HH','TM')]:
        rows=result['co_solved_samples'][ch]; assert np.array_equal([i['theta_inc_deg'] for i in rows],ANGLES)
        fields[pol]=np.array([complex(i['rcs_amp_real'],i['rcs_amp_imag']) for i in rows])
    return fields,{k:md.get(k) for k in ['mesh_convergence_certified','mesh_convergence','adaptive_mesh','condition_est_max','polynomial_degree','panel_count','linear_backend','quality_gate','execution_options']}
