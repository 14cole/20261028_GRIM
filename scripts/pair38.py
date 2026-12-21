"""Coordinate the fitting budget of all far lists sharing a buried high-contrast source."""
import numpy as np

def focus(hm):
    original=hm._fit_scales
    def selected(t):
        rows,cols=original(t)
        layout=t.oracle.layout
        props=layout['region_props']
        gains=np.ones(t.n)
        for i,s in enumerate(layout['ifaces']):
            a,b=props[s['r_m']],props[s['r_p']]
            if a['has_incident'] or b['has_incident']:continue
            key='eps' if t.oracle.pol=='TE' else 'mu'
            x,y=abs(a[key]),abs(b[key])
            if min(x,y)<=0 or max(x,y)<8*min(x,y):continue
            start,n=layout['dof_map'][i,'minus']
            gains[start:start+n]=4.
        return rows,cols*gains[t.order]
    hm._fit_scales=selected
