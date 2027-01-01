"""Review every direction of a refinement or compare two coherent .grim files."""
from __future__ import annotations

from argparse import ArgumentParser
import csv
from dataclasses import dataclass
import json
import os
from pathlib import Path
import sys
from tempfile import NamedTemporaryFile
from zipfile import BadZipFile

import numpy as np

from .files import direct_fields,restore_fine
from .refinement import angular_change,compare_samples,phase,motion_values,MAIN,WEAK


@dataclass
class Grid:
    axes: tuple
    field: np.ndarray
    conventions: tuple
    delta: np.ndarray | None
    diagnostics: list


def header(data):
    """Read the common axes and physical conventions without loading the field."""
    if (int(data['grim_format_version'])!=2 or str(data['storage_domain'])!='raw_field'
            or str(data['storage_kind'])!='complex'):
        raise ValueError("Use a version 2 archive with a complex raw field")
    units = json.loads(str(data['units']))
    if not isinstance(units,dict) or [units.get(k) for k in ('azimuth','elevation','frequency')]!=[
            'deg','deg','GHz']:
        raise ValueError("The angular and frequency axes must be in degrees and GHz")
    axes = tuple(data[key] for key in ('azimuths','elevations','frequencies','polarizations'))
    if any(a.ndim!=1 or a.size==0 or a.size!=len(np.unique(a)) for a in axes):
        raise ValueError("Expected nonempty one-dimensional axes with distinct labels")
    if (not all(a.dtype.kind in 'ifu' and np.isfinite(a).all() for a in axes[:3]) or
            not set(axes[3]).issubset({'VV','HH','VH','HV'})):
        raise ValueError("Invalid angular, frequency or V/H polarization axis")
    mode = str(data['full_wave_mode'])
    if mode not in ('monostatic','bistatic'):
        raise ValueError("Expected monostatic or fixed-transmitter bistatic data")
    tx = tuple(data['transmitter_az_el_deg']) if mode=='bistatic' else ()
    if mode=='bistatic' and (np.shape(tx)!=(2,) or not np.isfinite(tx).all()):
        raise ValueError("Invalid fixed transmitter")
    keys = ('time_convention','polarization_basis','phase_reference','amplitude_convention')
    conventions = (mode,tx)+tuple(str(data[k]) for k in keys)
    if any(not v for v in conventions[2:]):
        raise ValueError("Missing phase or amplitude convention")
    return axes,conventions


def read(path,*,refined=False):
    """Admit comparable version 2 fields. No power-only or implicit conversion."""
    with np.load(path,allow_pickle=False) as data:
        axes,conventions = header(data)
        shape = tuple(len(a) for a in axes)
        field = data['rcs_complex']
        if not np.iscomplexobj(field) or field.shape!=shape or not np.isfinite(field).all():
            raise ValueError("Invalid field array or inconsistent axis order")
        if refined and 'full_wave_change_complex' not in data:
            raise ValueError("No complex refinement data. Rerun with --verify or give a --reference file")
        need = refined or (refined is None and 'full_wave_change_complex' in data)
        delta = data['full_wave_change_complex'] if need else None
        diagnostics = json.loads(str(data['full_wave_diagnostics_json'])) if 'full_wave_diagnostics_json' in data else []
        if (not isinstance(diagnostics,list) or (diagnostics and len(diagnostics)!=shape[2])
                or not all(isinstance(row,dict) for row in diagnostics)):
            raise ValueError("Expected a list of per-frequency diagnostics")
    return Grid(axes,field,conventions,delta,diagnostics)


def align(grid,other):
    if grid.conventions!=other.conventions:
        raise ValueError("Different transmitter, mode, phase, polarization or amplitude conventions")
    if all(np.array_equal(u,v) for u,v in zip(grid.axes,other.axes)):
        return other.field
    order = []
    for u,v in zip(grid.axes,other.axes):
        if set(u)!=set(v):
            raise ValueError("The files must contain exactly the same axis values and polarizations")
        mapping = {x:i for i,x in enumerate(v)}
        order.append([mapping[x] for x in u])
    return other.field[np.ix_(*order)]


def evaluate(axes,test,other,*,reference=False,writer=None,diagnostics=None,correction=False):
    """Fields are ordered as fine, coarse or as prediction, external control."""
    az,el,ghz,pol = axes
    reference = reference or correction
    if writer is not None:
        first,second = ('test','control') if reference else ('fine','coarse')
        if correction:
            first,second = 'returned','fine'
        writer.writerow(['GHz','azimuth_deg','elevation_deg','channel','band',
            first+'_real_m',first+'_imag_m',second+'_real_m',second+'_imag_m',
            'signed_dB','phase_deg','absolute_error_m','relative_to_larger','complex_flag',
            'point_flag','angular_extra','local_change_m'])
    result = []
    for n,g in enumerate(ghz):
        f,y = test[:,:,n],other[:,:,n]
        s = compare_samples(f,y,reference=reference)
        angle = phase(f,y,s.peak)
        absolute = abs(s.delta)
        flags = s.relative>np.where(s.main,MAIN,WEAK)
        nearby = None
        if diagnostics and not reference:
            d = diagnostics[n].get('check_angular')
            if d is not None:
                nearby = angular_change(s,f,(az,el),d['electrical_radius'],d['monostatic'])
        def at(pos):
            i,j,k = pos
            return dict(azimuth_deg=float(az[i]),elevation_deg=float(el[j]),channel=str(pol[k]),
                        signed_dB=float(s.db[pos]),phase_deg=float(angle[pos]) if np.isfinite(angle[pos]) else None,
                        absolute_error_m=float(absolute[pos]))
        def band(mask):
            count = int(mask.sum())
            if count==0:
                return dict(samples=0)
            db = abs(s.db[mask])
            def worst(v):
                return at(np.unravel_index(np.where(mask,v,-1.).argmax(),mask.shape))
            return dict(samples=count,within_1dB_pct=float((db<=1.).mean()*100.),
                        over_1dB=int((db>1.).sum()),over_3dB=int((db>3.).sum()),
                        complex_flags=int(flags[mask].sum()),undefined_phase=int(np.isnan(angle[mask]).sum()),
                        worst_dB=worst(abs(s.db)),worst_complex=worst(absolute))
        result.append(dict(GHz=float(g),peak_m=float(abs(y if reference else f).max()),
                           worst_absolute_error_m=float(absolute.max()),through_floor=band(s.main),
                           weak=band(~s.main)))
        if correction:
            result[-1]['extrapolation_scale'] = float(diagnostics[n].get('extrapolation_scale',0.))
        if nearby is not None:
            point,extra,change = nearby
            result[-1]['check_angular'] = dict(point_count=int(point.sum()),extra_count=int(extra.sum()),
                                                window_deg=d['window_deg'])
        if writer is not None:
            for i,j,k in np.ndindex(f.shape):
                a,b = f[i,j,k],y[i,j,k]
                ang = angle[i,j,k]
                writer.writerow([g,az[i],el[j],pol[k],'main' if s.main[i,j,k] else 'weak',
                    a.real,a.imag,b.real,b.imag,s.db[i,j,k],ang if np.isfinite(ang) else '',
                    absolute[i,j,k],s.relative[i,j,k],int(flags[i,j,k])] +
                    (['','',''] if nearby is None else
                     [int(point[i,j,k]),int(extra[i,j,k]),change[i,j,k]]))
    return result


def sensitivity(axes,test,other,diagnostics,writer=None):
    """Repeat the same diagnostic on the direct fields. Never interpret an absent test as zero."""
    az,el,ghz,pol = axes
    if not diagnostics or not any('geometry_sensitivity' in r for r in diagnostics):
        raise ValueError("No geometry sensitivity data. Use a direct surface solve from this version")
    result = []
    smooth = any('smooth_check' in r for r in diagnostics)
    extra = ['smooth_final','smooth_coarse','smooth_any','either_flag'] if smooth else []
    if writer is not None:
        writer.writerow(['GHz','azimuth_deg','elevation_deg','channel','motion_flag',
                         'final_m','final_proxy_m','final_flag','coarse_m','coarse_proxy_m','coarse_flag']+extra)
    for n,g in enumerate(ghz):
        info = diagnostics[n]
        record = info.get('geometry_sensitivity')
        if record is None:
            result.append(dict(GHz=float(g),available=False))
            continue
        if not isinstance(record,dict) or ('coarse' in record)!=(other is not None):
            raise ValueError("Inconsistent geometry sensitivity record and refinement fields")
        def compute(x,source):
            v = x[:,:,n]
            m,p = motion_values(v,source,(az,el),record['electrical_radius'],record['monostatic'])
            return abs(v),p,m
        final = compute(test,info)
        earlier = compute(other,info['coarser']) if other is not None else None
        flagged = final[2] if earlier is None else final[2]|earlier[2]
        result.append(dict(GHz=float(g),available=True,window_deg=record['window_deg'],
                           count=int(flagged.sum()),recorded_count=record['count'],
                           final_count=int(final[2].sum()),
                           coarse_count=None if earlier is None else int(earlier[2].sum())))
        if smooth:
            from .smooth import flags
            sf = flags(info,flagged.shape)
            sc = None if earlier is None else flags(info['coarser'],flagged.shape)
            both = sf if sc is None else sf|sc
            combined = both|flagged
            result[-1].update(smooth_count=int(both.sum()),either_count=int(combined.sum()),
                              smooth_recorded=info['smooth_check']['combined_count'])
        if writer is not None:
            for i,j,k in np.ndindex(flagged.shape):
                def cols(v):
                    if v is None:
                        return ['','','']
                    return [v[0][i,j,k],v[1][i,j,k],int(v[2][i,j,k])]
                more = ([int(sf[i,j,k]),'' if sc is None else int(sc[i,j,k]),
                         int(both[i,j,k]),int(combined[i,j,k])] if smooth else [])
                writer.writerow([g,az[i],el[j],pol[k],int(flagged[i,j,k])]+cols(final)+cols(earlier)+more)
    return result


def review(path,reference=None,csv_path=None,*,motion=False,correction=False):
    if correction and (motion or reference is not None):
        raise ValueError("Use --correction alone, without --motion or --reference")
    if motion and reference is not None:
        raise ValueError("Use --motion with the surface output alone")
    grid = read(path,refined=None if motion else reference is None)
    if motion:
        test,other = ((grid.field,None) if grid.delta is None else
                      direct_fields(grid.field,grid.delta,grid.diagnostics))
        desc = 'geometry sensitivity of direct fields, before extrapolation'
        control = []
    elif correction:
        other = restore_fine(grid.field,grid.delta,grid.diagnostics)
        if not any(float(d.get('extrapolation_scale',0.)) for d in grid.diagnostics):
            raise ValueError("No extrapolation was applied. Review the direct grids without --correction")
        test = grid.field
        desc = 'returned field minus direct fine field, relative to the fine peak'
        control = []
    elif reference is None:
        test,other = direct_fields(grid.field,grid.delta,grid.diagnostics)
        desc = 'fine minus coarse, before extrapolation'
        control = []
    else:
        ref = read(reference)
        test,other = grid.field,align(grid,ref)
        desc = 'stored test minus stored external control'
        control = ref.diagnostics
    def alerts(records):
        return [dict(GHz=d.get('ghz'),alerts=d['alerts']) for d in records if d.get('alerts')]
    out = dict(comparison=desc,alerts=alerts(grid.diagnostics),control_alerts=alerts(control))
    if correction:
        out['coarser_alerts'] = alerts([d['coarser'] for d in grid.diagnostics
                                         if isinstance(d.get('coarser'),dict)])
    def produce(writer=None):
        if motion:
            return sensitivity(grid.axes,test,other,grid.diagnostics,writer)
        return evaluate(grid.axes,test,other,reference=reference is not None,
                        writer=writer,diagnostics=grid.diagnostics,correction=correction)
    if csv_path is None:
        out['frequencies'] = produce()
        return out
    csv_path = Path(csv_path)
    if csv_path.suffix.lower()!='.csv' or any(csv_path.resolve()==Path(p).resolve()
                                              for p in (path,reference) if p is not None):
        raise ValueError("Use a separate .csv output path")
    tmp = None
    try:
        with NamedTemporaryFile(mode='w',encoding='utf8',newline='',dir=csv_path.parent,
                                delete=False,suffix='.tmp') as stream:
            tmp = Path(stream.name)
            out['frequencies'] = produce(csv.writer(stream,lineterminator='\n'))
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(tmp,csv_path)
        tmp = None
    finally:
        if tmp is not None:
            tmp.unlink(missing_ok=True)
    return out


def main(argv=None):
    p = ArgumentParser(description=__doc__)
    p.add_argument('path',type=Path,help='FULL_WAVE .grim archive')
    p.add_argument('--reference',type=Path,help='Compare against a second compatible .grim file')
    p.add_argument('--motion',action='store_true',help='Inspect geometry sensitivity on one or both grids')
    p.add_argument('--correction',action='store_true',help='Inspect the change from the direct fine field')
    p.add_argument('--csv',dest='csv_path',type=Path,help='Write every sample to a CSV file')
    try:
        print(json.dumps(review(**vars(p.parse_args(argv))),allow_nan=False,indent=2))
        return 0
    except KeyboardInterrupt:
        print("Review canceled.",file=sys.stderr)
        return 130
    except (ValueError,KeyError,IndexError,TypeError,AttributeError,BadZipFile,OSError,EOFError,MemoryError,OverflowError) as exc:
        print(f"Cannot compare fields. {exc or 'Insufficient memory'}",file=sys.stderr)
        return 2


if __name__=='__main__':
    sys.exit(main())
