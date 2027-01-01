"""Optional all-sample acceptance against an independent FULL_WAVE control."""

from pathlib import Path
from zipfile import ZipFile

import numpy as np

from .files import CHANNELS, axis, conventions
from .grid_data import ERRORS, array_layout
from .review import header
from .topology import check


CHUNK = 65536


def distinct(output,control):
    a,b = Path(output),Path(control)
    if a.resolve()==b.resolve() or a.exists() and a.samefile(b):
        raise ValueError("Use a separate control file for the agreement check")


def _mapping(archive,axes,tx,cancel):
    lengths = dict(zip(('azimuths','elevations','frequencies','polarizations'),map(len,axes)))
    lengths['transmitter_az_el_deg'] = 2

    class Metadata:
        def __getitem__(self,key):
            check(cancel)
            entry = archive.getinfo(key+'.npy')
            with archive.open(entry) as stream:
                layout = array_layout(stream,entry)
                expected = (lengths[key],) if key in lengths else ()
                if (layout.shape!=expected or layout.dtype.kind not in 'iufU' or
                        layout.dtype.itemsize>(65536 if layout.size<=4 else 16)):
                    raise ValueError(f"Wrong control axis length or format for {key}")
                data = bytearray()
                while len(data)<layout.size*layout.dtype.itemsize:
                    check(cancel)
                    block = stream.read(CHUNK)
                    if not block:
                        raise ValueError(f"Truncated control data for {key}")
                    data.extend(block)
                value = np.frombuffer(data,dtype=layout.dtype)
                return value if expected else value[0]

    other,physical = header(Metadata())
    mode = 'monostatic' if tx is None else 'bistatic'
    if physical!=(mode,() if tx is None else tuple(tx),*conventions(tx).values()):
        raise ValueError("Different transmitter, mode, phase, polarization or amplitude conventions")
    mapping = []
    for target,source in zip(axes,other):
        j = np.argsort(target)
        k = np.argsort(source)
        if not np.array_equal(target[j],source[k]):
            raise ValueError("Control needs exactly the same axis values and polarizations")
        order = np.empty_like(j)
        order[k] = j
        mapping.append(order)
    return mapping


def _read(archive,mapping,field,cancel):
    shape = tuple(map(len,mapping))
    entry = archive.getinfo('rcs_complex.npy')
    with archive.open(entry) as stream:
        layout = array_layout(stream,entry)
        if layout.shape!=shape or layout.dtype.kind!='c' or layout.dtype.itemsize>16:
            raise ValueError("Control needs one complex64 or complex128 field for each grid point")
        if field is None:
            return
        if field.shape!=shape or field.dtype.kind!='c':
            raise ValueError("The test field must be complex with all four channels")
        for start in range(0,layout.size,CHUNK):
            check(cancel)
            end = min(layout.size,start+CHUNK)
            data = stream.read((end-start)*layout.dtype.itemsize)
            if len(data)!=(end-start)*layout.dtype.itemsize:
                raise ValueError("Truncated control field")
            ref = np.frombuffer(data,dtype=layout.dtype).astype(complex,copy=False)
            indexes = np.unravel_index(np.arange(start,end),shape,order='F' if layout.fortran else 'C')
            target = tuple(m[a] for m,a in zip(mapping,indexes))
            yield target,field[target],ref


def _compare(archive,axes,mapping,field,cancel):
    # Match fullwave.review's external-control classification. Pass once
    # for the per-frequency peak and once for the scores with that floor.
    az,el,ghz,pol = axes
    size = len(ghz)
    control = np.zeros(size)
    peak = np.zeros(size)
    for loc,test,ref in _read(archive,mapping,field,cancel):
        if not np.isfinite(ref).all() or not np.isfinite(test).all():
            raise ValueError("Cannot compare nonfinite fields")
        np.maximum.at(control,loc[2],abs(ref))
        np.maximum.at(peak,loc[2],abs(test))
    if not np.isfinite(control).all() or not np.isfinite(peak).all():
        raise ValueError("Cannot compare nonfinite fields")
    peak = np.where(control,control,np.where(peak,peak,1.))
    count = np.zeros((2,size,3),np.int64)
    best = np.full((2,size),-1.)
    worst = [[None]*size for _ in range(2)]
    absolute = np.zeros(size)
    for loc,test,ref in _read(archive,mapping,field,cancel):
        freq = loc[2]
        tiny = np.maximum(peak[freq]*1.e-15,np.nextafter(0.,1.))
        a,b = abs(test),abs(ref)
        delta = abs(test-ref)
        np.maximum.at(absolute,freq,delta)
        db = 20.*(np.log10(np.maximum(a,tiny))-np.log10(np.maximum(b,tiny)))
        err = abs(db)
        main = b>=peak[freq]*.01
        for band,mask in enumerate((main,~main)):
            indices = np.flatnonzero(mask)
            if not len(indices):
                continue
            which = freq[indices]
            for column,values in enumerate((1,err[indices]>1.,err[indices]>3.)):
                np.add.at(count[band,:,column],which,values)
            improved = err[indices]>best[band,which]
            if not improved.any():
                continue
            np.maximum.at(best[band],which,err[indices])
            selected = indices[improved & (err[indices]==best[band,which])]
            unique,first = np.unique(freq[selected],return_index=True)
            for n,j in zip(unique,selected[first]):
                i,k,_,p = (x[j] for x in loc)
                worst[band][n] = dict(azimuth_deg=float(az[i]),elevation_deg=float(el[k]),
                    channel=str(pol[p]),signed_dB=float(db[j]),absolute_error_m=float(delta[j]))
    if not np.isfinite(absolute).all():
        raise ValueError("Nonfinite difference between fields")
    rows = []
    failures = []
    for n,g in enumerate(ghz):
        check(cancel)
        row = dict(GHz=float(g),peak_m=float(control[n]),worst_absolute_error_m=float(absolute[n]))
        rows.append(row)
        for band,label in enumerate(('through_floor','weak')):
            samples,out1,out3 = map(int,count[band,n])
            w = worst[band][n]
            row[label] = dict(samples=samples,over_1dB=out1,over_3dB=out3,worst_dB=w)
            if out3 or not band and out1*100>samples:
                failures.append(f"{g:g} GHz {label}, {out3}/{samples} over 3 dB, {out1} over 1 dB. "
                    f"Worst {w['channel']} at az {w['azimuth_deg']:g}, el {w['elevation_deg']:g}, "
                    f"{w['signed_dB']:+.6g} dB, absolute error {w['absolute_error_m']:.5g} m")
    if failures:
        raise ValueError("External agreement check failed. "+" | ".join(failures))
    return rows


def assess(control,azimuths,elevations,frequencies,transmitter=None,field=None,*,cancel=None):
    """Header-only preflight without a field, full agreement check otherwise."""
    check(cancel)
    axes = tuple(axis(u,name) for u,name in zip((azimuths,elevations,frequencies),
                  ('azimuths','elevations','frequencies')))+(np.asarray(CHANNELS),)
    tx = None if transmitter is None else axis(transmitter,'transmitter')
    try:
        with ZipFile(control) as archive:
            names = archive.namelist()
            if len(names)!=len(set(names)):
                raise ValueError("Duplicate entries in agreement control")
            mapping = _mapping(archive,axes,tx,cancel)
            if field is None:
                list(_read(archive,mapping,None,cancel))
                return None
            return _compare(archive,axes,mapping,field,cancel)
    except ERRORS as exc:
        raise ValueError(f"Cannot read the control archive. {exc}") from exc
