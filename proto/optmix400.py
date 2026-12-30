from optmix import *
import numpy as np
j=json.loads(Path('cases/optmix400.json').read_text())
if __name__=='__main__':
    for mode,k,ref in [('worst',1,False),('worst',5,False),('worst',25,False),('worst',1,True),('average',1,False)]:
        result,proposals=study(j,k,target=j['target'],n=400,mode=mode,refine=ref)
        print('mode',mode,k,ref,'mix calls including verification',len(proposals),'max proposal difference',max(abs(np.array(proposals[:400])-j['proposals'])),flush=True)
        r=result[0]
        idx=np.argmin(abs(np.array(j['proposals'])-r.fractions[0]))
        print('primary',r.fractions[0],r.score_db-11,r.worst_mean_db-11,'nearest ref x',j['proposals'][idx],'coarse db',j['seeded_db'][idx],'peak lb',j['lb'][idx], 'best over average', min(j['avg_db']),flush=True)
        if not ref:
            assert max(abs(np.array(proposals[:400])-j['proposals']))<1e-12
            if mode=='average':assert abs((r.score_db-11)-min(j['avg_db']))<1e-6
