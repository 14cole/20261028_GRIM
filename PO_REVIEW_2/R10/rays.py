"""Read accumulated fields during one Automatic sweep on each mesh."""
import csv
import resource
import sys
import time

from reference import AZ,FREQ,SHAPES,HERE,POLS,np
from GRIM_Backend.po.calculation import mesh_estimate as m, round_body as rb
from ghost_backend.assembly.fields import radar_frame_basis


def surface(name,sides):
    outline=np.asarray(SHAPES[name])*.001
    body=rb.RoundBody(m.to_axis_frame([1.,0.,0.]),np.zeros(3),outline,
                      np.zeros(len(outline)-1,int),1.,0.,sides)
    tri,_=rb.mesh_of(body,1e-8)
    assert len(tri)==2*sides*(len(outline)-2)
    shape=m.MeshShape(tri)
    assert not shape.open_part_count
    return shape


def radar(field,basis):
    s=np.empty(field.shape[:2]+(2,2),complex)
    s[...,0,0],s[...,1,1]=field[...,0],field[...,1]
    s[...,0,1]=s[...,1,0]=field[...,2]
    return np.einsum("nai,nfab,nbj->nfij",basis,s,basis).diagonal(axis1=-2,axis2=-1)


def collect(shape,azimuths):
    looks,basis=radar_frame_basis(azimuths,[0],m.NOSE_AZIMUTH_DEG)
    freqs=np.asarray(FREQ,float)
    solver=m.MeshBody(shape)
    edges=solver.edges_at(freqs)
    steps=m.MAX_BOUNCES
    arrivals=np.zeros((steps,len(looks),len(freqs),3),complex)
    idx={v.tobytes():i for i,v in enumerate(looks)}
    original=solver._bounces._radiate

    def capture(field,look,*args):
        # _follow loops from zero for the second hit. Multiple split batches
        # can radiate during one bounce. Preserve the original accumulator.
        order=sys._getframe(1).f_locals["bounce"]+1
        i=idx[look.tobytes()]
        before=field.copy()
        original(field,look,*args)
        change=field-before
        arrivals[order,i,:,0]+=change[:,0,0]
        arrivals[order,i,:,1]+=change[:,1,1]
        arrivals[order,i,:,2]+=.5*(change[:,0,1]+change[:,1,0])
    solver._bounces._radiate=capture
    auto=solver.fields(looks,freqs,edges=edges,workers=1)
    del solver._bounces._radiate

    arrivals[0]=m.MeshBody(shape,bounces=1).fields(looks,freqs,edges=edges,workers=1)
    total=arrivals.cumsum(axis=0)
    check=abs(total[-1]-auto).max()
    selected=np.flatnonzero(np.isin(azimuths,[15,45,75]))
    if len(selected):
        for limit in (2,5,10):
            direct=m.MeshBody(shape,bounces=limit).fields(looks[selected],freqs,edges=edges,workers=1)
            check=max(check,abs(total[limit-1,selected]-direct).max())
    assert check < 1e-11,check
    counted={}
    warnings=m._count_bounces(counted,solver,None)
    return (np.stack([radar(x,basis) for x in total]),solver.most_bounces,solver.left_over,
            check,counted["all_bounces"],warnings)


def run():
    with (HERE/"rays.csv").open("w") as handle,(HERE/"traces.csv").open("w") as metrics:
        w=csv.writer(handle,lineterminator="\n")
        w.writerow("shape sides az_deg el_deg GHz pol cap re_m im_m".split())
        info=csv.writer(metrics,lineterminator="\n")
        info.writerow("shape sides triangles az_deg most left all_bounces max_check_m seconds peak_MiB".split())
        for sides in (40,80):
            for name in SHAPES:
                start=time.perf_counter()
                shape=surface(name,sides)
                print(name,sides,len(shape.triangles),flush=True)
                vals,most,left,err,all_done,warnings=collect(shape,AZ)
                elapsed=time.perf_counter()-start
                print(name,sides,round(elapsed,2),max(most),max(left),err,warnings,flush=True)
                for i,az in enumerate(AZ):
                    info.writerow([name,sides,len(shape.triangles),az,most[i],left[i],int(all_done),
                                   err,elapsed,resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024])
                    for k,f in enumerate(FREQ):
                        for p,pol in enumerate(POLS):
                            for cap,v in enumerate(vals[:,i,k,p],1):
                                w.writerow([name,sides,az,0,f,pol,cap,v.real,v.imag])
                metrics.flush()
                handle.flush()


if __name__=="__main__":
    run()
