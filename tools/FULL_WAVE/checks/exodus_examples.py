"""Generate small independent Exodus file fixtures. Test writers only."""
from pathlib import Path

import numpy as np


def create(path,fmt):
    from netCDF4 import Dataset
    with Dataset(path,'w',format=fmt) as f:
        f.title = "Two groups of shell triangles"
        f.createDimension('num_nodes',4)
        f.createDimension('num_el_blk',2)
        f.createDimension('num_el_in_blk1',1)
        f.createDimension('num_el_in_blk2',3)
        f.createDimension('num_nod_per_el',3)
        f.createDimension('len_name',33)
        f.createDimension('time_step',None)
        arr = np.array([[0.,0.,0.],[.1,0.,0.],[0.,.1,0.],[0.,0.,.1]])
        for i,axis in enumerate('xyz'):
            f.createVariable('coord'+axis,'f8',('num_nodes',))[:] = arr[:,i]
        wide = fmt in ('NETCDF3_64BIT_DATA','NETCDF4')
        kind = 'i8' if wide else 'i4'
        f.createVariable('eb_prop1',kind,('num_el_blk',))[:] = [11,33]
        names = f.createVariable('eb_names','S1',('num_el_blk','len_name'))
        names[:] = np.array(['face','body'],dtype='S33').view('S1').reshape(2,33)
        for i,t in enumerate([[[1,3,2]],[[1,2,4],[1,4,3],[2,3,4]]],1):
            options = dict(compression='zlib',shuffle=True,chunksizes=(2,3)) if 'NETCDF4' in fmt and i==2 else {}
            v = f.createVariable('connect'+str(i),kind,('num_el_in_blk'+str(i),'num_nod_per_el'),**options)
            v.elem_type = 'TRISHELL3'
            v[:] = np.array(t)
        f.createVariable('time_whole','f8',('time_step',))[:] = [0.,.2]


def run():
    out = Path('checks/data')
    out.mkdir(exist_ok=True)
    for name,kind in [('cdf1','NETCDF3_CLASSIC'),('cdf2','NETCDF3_64BIT_OFFSET'),
                      ('cdf5','NETCDF3_64BIT_DATA'),('nc4','NETCDF4'),('nc4classic','NETCDF4_CLASSIC')]:
        create(out/(name+'.exo'),kind)


if __name__=='__main__':
    run()
