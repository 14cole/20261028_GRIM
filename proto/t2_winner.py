from t2_run import *
case=next(j for j in json.loads(Path('cases/t2_grid.json').read_text()) if j['fac']==1 and j['R']==375 and j['n']==5)
case['name']='Rank'
print(inv(case,1),flush=True)
# Use exactly the grid's values and restore the speed of light in this solver.
start,step=(round(case['layers'][-1][0]*x,14) for x in (.5,.25))
case['layers'][-1][0]=float(d.DesignGrid([c.LayerConfig(0,False,'','',0,inv_t_min_in=start,inv_t_accuracy_in=step,inv_t_max_in=start*2+1e-12)]).design(2)[0][0])
print('actual last',case['layers'][-1][0],flush=True)
print('witness',c.compute_metal_loss_db_many(case['GHz'],0.,layers(case),'te',thickness_scale=case['shift']*c.C0/299792458),flush=True)
print('verify',verify(case),flush=True)
