"""Exercise the actual Off Angle computation and Material Mix's listed recipes."""
from t2_run import *
from PySide6.QtWidgets import QApplication
from ibc.ui import ImpedanceGui
app=QApplication([])
g=ImpedanceGui()
data=json.load(open('cases/t2_angle.json'))
for j in data['off_angle']:
    ls=layers(j)
    angle=j['deg']
    _,_,hi,_=g._compute_angle_mode(ls,cfg(j),[float(angle)],j['GHz'],j['pol'])
    est=float(np.max(hi['metal_loss_db']))
    at=c.compute_metal_loss_db_many(j['GHz'],angle,ls,j['pol'],thickness_scale=j['shift']*c.C0/299792458)[0]
    assert abs(at)<1e-5,at
    print('Off',angle,j['pol'],j['name'],est,at,'MISS' if est<-.1 else 'ok','false-pass' if est < -10 else '',flush=True)
for j in data['mix']:
    t,e,m,l=j['layers'][0]
    comps=[dict(file=str(i),parts=50.,density=1.) for i in range(2)]
    def table(i):
        z=(.9,1.1)[int(str(i))]*(1-1j*l)
        return c.MaterialTable([.1,55.],[e*z]*2,[m*z]*2)
    perf=dict(angles=[0],wave_pol='te',metric_key='metal_loss_db',target=-10,direction='at_most',unit='dB')
    req=d.MixSearchRequest(cfg(j),comps,j['GHz'],c.normalize_mix_rule('linear'),False,True,None,t,perf,'worst',13707,[.5,.5],[.5,.5],1,1,False)
    cand=d.run_mix_search(req,read_table=table)[0][0]
    got=cand.worst_mean_db-10.
    print('Mix',j['name'],got,j['lower'],j['upper'],'MISS' if got<j['lower']-.1 else 'ok',flush=True)
