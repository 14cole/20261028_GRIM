"""Numerical cost of the stack prototype on the tilted fixture. Compute stage only."""
from tilt import *
from ghost_backend.assembly.fields import radar_frame_basis
from contextlib import nullcontext

def bench():
    xy=np.array([[-X,-Y],[X,-Y],[X,Y],[-X,Y]])/2
    corners=xy[:,0,None]*u+xy[:,1,None]*v
    tri=corners[[[0,1,2],[0,2,3]]]
    body=m.MeshBody(m.MeshShape(m.to_axis_frame(tri)),bounces=1)
    z=np.array([scalar(stack,float(f)) for f in F])
    directions,basis=radar_frame_basis(az,el,90.)
    ed=body.edges_at(F)
    def run():
        fields=body.fields(directions,F,impedance=z,workers=1,edges=ed)
        J=fields[:,:,[0,2,2,1]].reshape(len(directions),len(F),2,2)
        return np.einsum('nai,nfab,nbj->nfij',basis,J,basis).reshape(len(az),len(el),len(F),4)[...,[0,3,1]]
    answers={}
    cpu={'local':[],'stack':[]}
    with open('cost.csv','w') as out:
        w=csv.writer(out)
        w.writerow('method CPU_s wall_s max_field_repeat_m'.split())
        for label in ['local','stack','stack','local']*3:
            with prototype(stack) if label=='stack' else nullcontext():
                if label not in answers:answers[label]=run()
                t=time.process_time();tt=time.perf_counter()
                x=run()
                dt=time.process_time()-t;dw=time.perf_counter()-tt
                cpu[label].append(dt)
                w.writerow([label,dt,dw,np.max(abs(x-answers[label]))])
    print('CPU medians local,stack',*[np.median(v) for v in cpu.values()])
    print('time ratio stack/local',np.median(cpu['stack'])/np.median(cpu['local']))
    rows=list(csv.DictReader(open('tilt.csv')))
    for k,c in [('local','csv_dBsm'),('stack','stack_dBsm')]:
        print('max deviation from tilt.csv, dB',k,np.max(abs(db(answers[k]).reshape(-1)-np.array([float(r[c]) for r in rows]))))
if __name__=='__main__':bench()
