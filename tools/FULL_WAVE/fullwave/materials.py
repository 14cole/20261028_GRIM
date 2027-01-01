"""GHOST-compatible material tables. SI internally, GHz at the public API."""
from __future__ import annotations

import csv
from dataclasses import dataclass
from numbers import Real
from pathlib import Path
import re

import numpy as np

C0 = 299792458.
ETA0 = 376.730313668
SCALES = {"m": 1., "cm": .01, "mm": .001, "in": .0254, "ft": .3048}


def _column(label):
    name = re.sub(r"[\s_()\[\]{}-]", "", label.casefold().replace('ω', 'ohm'))
    if match := re.fullmatch(r"(?:frequency|freq|f)([kmg]?hz)", name):
        return "f", {"hz": 1., "khz": 1.e3, "mhz": 1.e6, "ghz": 1.e9}[match[1]]
    if match := re.fullmatch(r"(?:eps|epsr|epsilonr|relativepermittivity)(real|imag)", name):
        return 'eps_'+match[1], 1.
    if match := re.fullmatch(r"(?:mu|mur|relativepermeability)(real|imag)", name):
        return 'mu_'+match[1], 1.
    if match := re.fullmatch(r"(resistance|reactance)ohms?", name):
        return match[1], 1.
    raise ValueError(f"Unknown CSV quantity or missing units in {label!r}")


def value(v):
    """A scalar or [real, imaginary]."""
    if (isinstance(v,(list,tuple,np.ndarray)) and np.shape(v)==(2,) and
            all(isinstance(a,Real) and not isinstance(a,bool) for a in v)):
        x = complex(float(v[0]), float(v[1]))
    elif np.isscalar(v) and not isinstance(v, (str, bytes, bool, np.bool_)):
        x = complex(v)
    else:
        raise ValueError("Use a number or [real, imaginary] for a complex property")
    if not np.isfinite(x):
        raise ValueError("Material values must be finite")
    return x


def passive(property_value, kind):
    if not np.isfinite(property_value).all():
        raise ValueError(f"{kind} must be finite")
    if kind == 'impedance':
        if np.any(np.real(property_value)<0):
            raise ValueError("Negative resistance is active and unsupported")
    elif np.any(np.imag(property_value)>0):
        raise ValueError(f"Use a nonpositive imaginary part for passive {kind} with exp(+jwt)")
    return property_value


@dataclass(frozen=True)
class Table:
    hz: np.ndarray
    data: tuple[np.ndarray, ...]

    @property
    def kind(self):
        return "impedance" if len(self.data) == 1 else "bulk"

    def at(self, ghz):
        x = float(ghz)*1.e9
        # A decimal endpoint written in MHz can land one representable
        # value outside the range when converted back from GHz. Require an
        # exact endpoint match in the public unit. Do not merge close rows.
        if x<self.hz[0] and float(ghz)==self.hz[0]/1.e9:
            x = self.hz[0]
        if x>self.hz[-1] and float(ghz)==self.hz[-1]/1.e9:
            x = self.hz[-1]
        if not self.hz[0] <= x <= self.hz[-1]:
            raise ValueError(f"{ghz:g} GHz outside material table. Extrapolation is disabled")
        return tuple(complex(np.interp(x, self.hz, a)) for a in self.data)


def read_table(path):
    try:
        return _read_table(path)
    except csv.Error as exc:
        raise ValueError(f"Malformed material CSV in {Path(path).name}. {exc}") from exc


def _read_table(path):
    with Path(path).open(encoding="utf-8-sig", newline="") as f:
        lines = (line for line in f if line.strip() and not line.lstrip().startswith('#'))
        reader = csv.reader(lines, strict=True)
        labels = next(reader, [])
        cols = [_column(key) for key in labels]
        names = [name for name, _ in cols]
        if len(set(names)) != len(names):
            raise ValueError("Each CSV quantity must appear exactly once")
        bulk = {'f', 'eps_real', 'eps_imag', 'mu_real', 'mu_imag'}
        skin = {'f', 'resistance', 'reactance'}
        if set(names) not in (skin, bulk):
            raise ValueError("Use the GHOST bulk or impedance header with explicit frequency units")
        rows = []
        for row in reader:
            if len(row) != len(names):
                raise ValueError("CSV row width differs from the header")
            rows.append([float(x) for x in row])
    if not rows or not np.isfinite(rows).all():
        raise ValueError("Material table requires finite numeric rows")
    a = dict(zip(names, np.asarray(rows).T))
    hz = a['f']*cols[names.index('f')][1]
    order = np.argsort(hz)
    hz = hz[order]
    if not np.isfinite(hz).all() or hz[0] <= 0 or np.any(np.diff(hz) <= 0):
        raise ValueError("CSV frequencies must be finite, positive and unique")
    if set(names) == skin:
        data = (passive(a['resistance']+1j*a['reactance'], 'impedance')[order],)
    else:
        data = tuple(passive(a[key+'_real']+1j*a[key+'_imag'], key)[order] for key in ('eps', 'mu'))
    return Table(hz, data)


@dataclass(frozen=True, eq=False)
class TableInput:
    """Private to one sweep. The path remains relative to the model root."""
    name: str
    data: Table


def require_damping(eps,mu):
    """For a sign change, take the absorbing branch and avoid a lossless interface pole."""
    for values,name in ((eps,'permittivity'),(mu,'permeability')):
        z = np.asarray(values)
        if np.any((z.real<=0.)&(z.imag>=0.)):
            raise ValueError(f"Zero or negative real {name} needs measured loss (negative imaginary "
                             "part). Lossless sign changes and zero coefficients are unsupported")


def prepare_tables(frequencies, blocks, materials, root, cancel):
    """Check every requested frequency before meshing. Never edit the input maps."""
    from .topology import check
    files = {}
    low,high = frequencies.min(),frequencies.max()

    def load(name, kind):
        if not isinstance(name,(str,Path)):
            raise ValueError("Use a file name for a CSV material table")
        path = str(Path(name))
        if path not in files:
            check(cancel)
            table = read_table(Path(root)/path)
            table.at(low)
            table.at(high)
            files[path] = TableInput(path,table)
        entry = files[path]
        if entry.data.kind!=kind:
            raise ValueError(f"Expected {kind} data in {Path(path).name}")
        return entry

    props = dict(materials or {})
    for name,spec in props.items():
        if not isinstance(spec,dict) or 'table' not in spec:
            continue
        if set(spec)!={'table'}:
            raise ValueError("Supply a bulk CSV alone or specify eps and mu")
        entry = load(spec['table'],'bulk')
        check(cancel)
        require_damping(*(np.interp(frequencies*1.e9,entry.data.hz,component)
                          for component in entry.data.data))
        props[name] = dict(table=entry)

    specs = blocks
    if isinstance(blocks,dict):
        specs = {}
        for name,original in blocks.items():
            spec = specs[name] = dict(original)
            for key in ('sheet','impedance'):
                if isinstance(spec.get(key),str):
                    spec[key] = load(spec[key],'impedance')
    return specs,props


def source_laws(specs):
    """Restore file names for the public entry point after a shielding reduction."""
    def original(v):
        if isinstance(v,TableInput):
            return v.name
        if isinstance(v,dict) and set(v)=={'grid'}:
            return dict(grid=str(Path(v['grid'])))
        return v
    return [{key:original(value) for key,value in spec.items()} for spec in specs]


def impedance(v, ghz, root):
    if isinstance(v, (str, TableInput)):
        table = v.data if isinstance(v,TableInput) else read_table(Path(root)/v)
        if table.kind != "impedance":
            raise ValueError("Expected an impedance table in ohms")
        return table.at(ghz)[0]
    return passive(value(v), 'impedance')


def bulk(spec, ghz, root):
    if not isinstance(spec, dict):
        raise ValueError("Specify a material as eps and mu or a bulk CSV table")
    if set(spec) == {"table"}:
        ref = spec['table']
        table = ref.data if isinstance(ref,TableInput) else read_table(Path(root)/ref)
        if table.kind != "bulk":
            raise ValueError("Expected a table of relative eps and mu")
        return table.at(ghz)
    if not spec or set(spec)-{"eps", "mu"}:
        raise ValueError("Use eps and mu or a bulk table for a homogeneous material")
    return tuple(passive(value(spec.get(key, 1.)), key) for key in ('eps', 'mu'))
