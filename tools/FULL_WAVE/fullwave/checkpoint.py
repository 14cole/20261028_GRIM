"""Optional, atomic per-frequency checkpoints for long direct sweeps."""
from __future__ import annotations

from dataclasses import asdict
import hashlib
import json
import os
from pathlib import Path
import sys
from zipfile import BadZipFile

import numpy as np
import scipy

from .files import Result
from .topology import check


def _encode(x):
    if isinstance(x, os.PathLike):
        return os.fspath(x)
    if isinstance(x, np.ndarray):
        return x.tolist()
    if isinstance(x, np.generic):
        y = x.item()
        if isinstance(y, np.generic):
            raise ValueError('Use standard precision inputs for a checkpointed sweep')
        return y
    if isinstance(x, complex):
        return [x.real, x.imag]
    raise ValueError("Checkpoints require JSON material descriptions. Remove callables or omit resume_dir")


def _json(x):
    return json.dumps(x, default=_encode, allow_nan=False, separators=(',', ':')).encode('utf8')


def _key_value(x):
    """Preserve types that the material parser distinguishes.

    In particular, a complex scalar and a pair of reals can have
    different meanings in a spatial law. Tag every container so a
    user array cannot masquerade as a tagged scalar.
    """
    if isinstance(x, dict):
        return ('map', [(_key_value(k), _key_value(v)) for k,v in x.items()])
    if isinstance(x, (list, tuple)):
        return ('sequence', [_key_value(v) for v in x])
    if isinstance(x, np.ndarray):
        return ('array', x.dtype.str, x.shape, _key_value(x.tolist()))
    if isinstance(x, np.generic):
        return ('number', x.dtype.str, _key_value(_encode(x)))
    if isinstance(x, complex):
        return ('complex', x.real, x.imag)
    if isinstance(x, os.PathLike):
        return ('path', os.fspath(x))
    return x


def _array(h, a, cancel):
    if a is None:
        h.update(b'none')
        return
    b = np.ascontiguousarray(a)
    h.update(_json((b.dtype.str, b.shape)))
    raw = memoryview(b).cast('B')
    for start in range(0, len(raw), 1 << 20):
        check(cancel)
        h.update(raw[start:start+(1 << 20)])


def _files(root, blocks, materials):
    """The supported external material dependencies, including spatial grids."""
    def data(x):
        if isinstance(x, dict) and set(x) == {'grid'}:
            yield root / x['grid']
    for item in (materials or {}).values():
        if isinstance(item, dict):
            if 'table' in item:
                yield root / item['table']
            for k in ('eps', 'mu'):
                yield from data(item.get(k))
    for item in (blocks or {}).values():
        for k in ('sheet', 'impedance'):
            if isinstance(item.get(k), str):
                yield root / item[k]
            else:
                yield from data(item.get(k))


def _file(h, path, cancel):
    before = path.stat()
    h.update(_json((path.name, before.st_size)))
    with path.open('rb') as stream:
        while True:
            check(cancel)
            buf = stream.read(1 << 20)
            if not buf:
                break
            h.update(buf)
    return before


def _signature(row, arrays, cancel):
    h = hashlib.sha256(_json(row))
    for a in arrays:
        _array(h, a, cancel)
    return h.hexdigest()


class Checkpoints:
    """Use a private directory. A digest detects stale data and accidental changes."""

    def __init__(self, folder, geometry, blocks, materials, options, axes, tx, root, cancel, progress):
        self.folder = Path(folder)
        self.axes, self.tx = axes, tx
        self.cancel, self.progress = cancel, progress
        t, b, names = geometry
        if blocks is not None and (not isinstance(blocks, dict) or not all(isinstance(k,str) for k in blocks)):
            raise ValueError("Map each named block in a dictionary")
        job = (names, blocks, materials, asdict(options), tx)
        h = hashlib.sha256(_json(('FULL_WAVE 2', sys.version, sys.platform, np.__version__,
                                  scipy.__version__, _key_value(job))))
        for a in (t, b, *axes):
            _array(h, a, cancel)
        code = Path(__file__).resolve().parent
        for path in sorted(code.glob('*.py')):
            _file(h, path, cancel)
        _file(h, code / 'lib' / ('wave.dll' if sys.platform == 'win32' else 'wave.so'), cancel)
        inputs = dict.fromkeys(_files(Path(root), blocks, materials))
        self.files = {p:_file(h, p, cancel) for p in inputs}
        self.key = h.hexdigest()
        self.folder.mkdir(parents=True, exist_ok=True)
        self.check()

    def check(self):
        check(self.cancel)
        for p, old in self.files.items():
            now = p.stat()
            if (now.st_size, now.st_mtime_ns, now.st_ino) != (old.st_size, old.st_mtime_ns, old.st_ino):
                raise ValueError(f"Material input {p.name} changed during the sweep. Restart with fixed inputs")

    def distinguish(self,method):
        """Separate automatic choices that depend on available system RAM."""
        self.key = hashlib.sha256(_json((self.key,method))).hexdigest()

    def path(self, i):
        return self.folder / f'fw-{self.key}-{i}.grim'

    def save(self, i, info, data, changes, difference):
        self.check()
        sl = slice(i, i+1)
        az, el, freq = self.axes
        arrays = tuple(None if x is None else x[:, :, sl, :] for x in (data, changes, difference))
        header = dict(info, checkpoint_key=self.key, checkpoint_index=i)
        header['checkpoint_sha256'] = _signature(header, arrays, self.cancel)
        out = Result(az, el, freq[sl], arrays[0], [header], self.tx, *arrays[1:])
        out.save(self.path(i), cancel=self.cancel)
        if self.progress:
            self.progress(f"Saved completed frequency {freq[i]:g} GHz in the resume directory.")

    def read(self, i):
        """Return a complete frequency only after checking axes, job, fields and diagnostics."""
        self.check()
        path = self.path(i)
        if not path.exists():
            return None
        az, el, freq = self.axes
        mode = 'monostatic' if self.tx is None else 'bistatic'
        shape = (len(az), len(el), 1, 4)
        def expect(ok):
            if not ok:
                raise ValueError("Mismatch")
        try:
            with np.load(path, allow_pickle=False) as f:
                expect(int(f['grim_format_version']) == 2 and str(f['storage_kind']) == 'complex')
                expect(str(f['storage_domain']) == 'raw_field' and str(f['full_wave_mode']) == mode)
                if self.tx is not None:
                    expect(np.array_equal(f['transmitter_az_el_deg'], self.tx))
                for k, expected in zip(('azimuths','elevations','frequencies','polarizations'),
                                       (az, el, freq[i:i+1], ['VV','HH','VH','HV'])):
                    expect(np.array_equal(f[k], expected))
                info, = json.loads(str(f['full_wave_diagnostics_json']))
                expect(isinstance(info,dict) and info['checkpoint_key']==self.key)
                expect(info['ghz']==freq[i] and info['checkpoint_index']==i)
                stamp = info.pop('checkpoint_sha256')
                arrays = []
                for name, dtype in (('rcs_complex', complex), ('full_wave_change_db', np.float32),
                                    ('full_wave_change_complex', complex)):
                    a = f[name] if name in f else None
                    if a is not None:
                        expect(a.shape == shape and a.dtype == dtype and np.isfinite(a).all())
                    arrays.append(a)
                expect(arrays[0] is not None and (arrays[1] is None) == (arrays[2] is None))
                expect(_signature(info, arrays, self.cancel) == stamp)
        except InterruptedError:
            raise
        except (OSError, EOFError, ValueError, KeyError, TypeError, AttributeError,
                OverflowError, BadZipFile) as exc:
            raise ValueError(f"Invalid checkpoint {path.name}. Move it aside or use a new resume directory") from exc
        del info['checkpoint_key'], info['checkpoint_index']
        info['resumed'] = True
        info['notes'].append("Loaded a complete checkpoint. Timings belong to the original solve")
        if self.progress:
            self.progress(f"Reusing completed frequency {freq[i]:g} GHz.")
            for message in info['alerts']:
                self.progress(f"Warning at {freq[i]:g} GHz. {message}")
        return info, *arrays
