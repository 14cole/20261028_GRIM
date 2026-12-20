"""Controlled row-specific experiment on the pinned nested fixture."""
import numpy as np
def adjust(target,rows,record):
    layout=target.oracle.layout
    if layout['polarization']!='TM':return rows
    assert len(layout['ifaces'])==2
    keys=[]
    updated=rows.copy()
    for mi,iface in enumerate(layout['ifaces']):
        if not any(layout['region_props'][r].get('has_incident') for r in (iface['r_m'],iface['r_p'])):
            start,size=layout['dof_map'][mi,'minus']
            ix=target.position[np.arange(start,start+size)]
            assert np.array_equal(target.order[ix],np.arange(start,start+size))
            updated[ix]*=2.
            keys.append([int(start),int(size)])
    assert len(keys)==1
    record['doubled_flux']=keys
    return updated
