"""Experimental translation reuse for the controlled fixture. Process-local only."""
import numpy as np
from ghost_backend.assembly import fields as g

def grid_factor(xyz,dirs,f):
    xyz=np.asarray(xyz)
    axes=[np.unique(x) for x in xyz.T]
    if np.prod(list(map(len,axes)))!=len(xyz) or len(np.unique(xyz,axis=0))!=len(xyz):
        return None
    # Exact Cartesian product. Irregular spacings work, too.
    u=dirs/np.linalg.norm(dirs,axis=1)[:,None]
    phase=4j*np.pi*f*1e9/299792458
    ans=np.ones(len(dirs),complex)
    for j,x in enumerate(axes):
        if len(x)>2 and np.array_equal(x,np.linspace(x[0],x[-1],len(x))):
            t=phase.imag*u[:,j]*(x[-1]-x[0])/(len(x)-1)
            ans*=len(x)*np.exp(phase*u[:,j]*((x[-1]+x[0])/2))*np.sinc(len(x)*t/(2*np.pi))/np.sinc(t/(2*np.pi))
        else:
            ans*=sum(np.exp(phase*u[:,j]*a) for a in x)
    return ans

def identical(points):
    p=points[0]
    return all(b['pattern'] is p['pattern'] and
               np.array_equal(b['aperture_normal'],p['aperture_normal']) and
               np.array_equal(b.get('roll_ref'),p.get('roll_ref')) and
               b.get('one_sided',True)==p.get('one_sided',True) for b in points)

def translated(lines,shadows):
    a=lines[0]
    def key(l):
        return [l.get(s) for s in ['psi_te_deg','psi_tm_deg','grazing_taper_deg','max_piece_length_m']]
    if a.get('segment_normals') is None:return False
    for i,b in enumerate(lines):
        if (a['delta'] is not b['delta'] or key(a)!=key(b) or
            not np.array_equal(a['segment_normals'],b['segment_normals']) or
            not np.array_equal(np.diff(a['perimeter'],axis=0),np.diff(b['perimeter'],axis=0))):
            return False
        if shadows and shadows[0] is not None:
            s=shadows[i]
            if s is None or s.shape!=shadows[0].shape or len(s._looks) or not np.array_equal(s._whole,shadows[0]._whole):
                return False
    return True

def install():
    old=g.sum_features
    def grouped(body,lines,dirs,f,**kw):
        pts=kw.get('points')
        vis=kw.get('_point_visibility_matrix')
        lv=kw.get('_line_visibility_matrices')
        if (body is not None or kw.get('retain_feature_amplitudes',True) or
            kw.get('mode')!='coherent' or not pts or not lines or not identical(pts) or
            (kw.get('occluder') is not None and (vis is None or not lv or any(x is None for x in lv))) or
            (vis is not None and not np.all(vis._packed==vis._packed[0]))):
            print('fallback points',flush=True)
            return old(body,lines,dirs,f,**kw)
        p=pts[0]
        fac=grid_factor([b['location'] for b in pts],dirs,f)
        if fac is None:return old(body,lines,dirs,f,**kw)
        share=translated(lines,lv)
        fac2=None
        if share:
            fac2=grid_factor([np.asarray(b['perimeter'])[0]-np.asarray(lines[0]['perimeter'])[0] for b in lines],dirs,f)
        if fac2 is None:print('fallback lines',flush=True)
        opts=dict(kw,points=(),_point_visibility_matrix=None)
        if fac2 is not None:
            lines=lines[:1]
            if lv:opts['_line_visibility_matrices']=lv[:1]
        result=old(body,lines,dirs,f,**opts)
        point=g.point_scatterer_amplitude(p['pattern'],np.zeros(3),p['aperture_normal'],dirs,f,
                                        roll_ref=p.get('roll_ref'),one_sided=p.get('one_sided',True),
                                        _visibility=None if vis is None else vis.row(0),cancel_check=kw.get('cancel_check'))
        for k in ['F_vv','F_hh','F_vh']:
            if fac2 is not None:result['feature_amp_total'][k]*=fac2
            result['feature_amp_total'][k]+=fac*point[k]
        result.update(g.combine(result['body_amp'],[result['feature_amp_total']],mode='coherent'))
        for ch in ('vv','hh','vh'):result['dbsm_'+ch]=g.dbsm(result['sigma_'+ch])
        return result
    g.sum_features=grouped
