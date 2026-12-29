"""Atomic, input-verified frequency checkpoints for desktop 2-D sweeps.

Archives contain column arrays and JSON only (never executable pickle). A
completed frequency is reusable only with matching inputs, material contents,
backend source, precision, quality settings, and an intact content digest.
"""
import hashlib
import json
import os
from pathlib import Path
import tempfile
import zipfile
import numpy as np


def _json(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), default=lambda v: v.item())


def _sha(path):
    digest = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(chunk)
    return digest.hexdigest()


def input_identity(arguments, options, precision, certified, solver_kind='2d'):
    from ghost_backend.twod.geometry import _material_base_dir_for_snapshot
    from ghost_backend.twod.preparation import material_fingerprints
    snapshot = arguments['geometry_snapshot']
    base = _material_base_dir_for_snapshot(snapshot, arguments.get('material_base_dir'))
    files = material_fingerprints(snapshot, base)
    source = hashlib.sha256()
    backend = Path(__file__).resolve().parents[1]
    folders = ('twod', 'compressed', 'fmm', 'linalg', 'execution', 'runs', 'geometry')
    if solver_kind == 'bor':
        folders += ('bor',)
    for folder in folders:
        for path in sorted(p for p in (backend / folder).rglob('*')
                           if p.is_file() and p.suffix in ('.py','.f','.f90','.c','.dll','.so')):
            source.update(str(path.relative_to(backend)).replace('\\', '/').encode('utf-8'))
            source.update(path.read_bytes())
    inputs = {key: value for key,value in arguments.items()
              if key not in ('progress_callback', 'abort_event', 'frequencies_ghz')}
    # Both potentials obey the same boundary laws but differ on a finite mesh.
    if solver_kind == '2d':
        from ghost_backend.execution.options import coating_potential
        inputs['coating_potential'] = coating_potential()
    # With a shared mesh reference, the sweep controls its conservative scale.
    if arguments.get('mesh_reference_ghz') is not None:
        inputs['mesh_frequencies_ghz'] = arguments['frequencies_ghz']
    return hashlib.sha256(_json(dict(inputs=inputs, options=options, precision=precision,
        certified=certified, solver_kind=solver_kind, materials=files,
        source=source.hexdigest(), schema=2)).encode('utf-8')).hexdigest()


class FrequencyCheckpoints:
    def __init__(self, directory, identity, certified, *, create=True):
        self.directory = Path(directory) / identity
        if create:
            self.directory.mkdir(parents=True, exist_ok=True)
        self.identity = identity
        self.certified = bool(certified)

    def _path(self, frequency):
        key = hashlib.sha256(float(frequency).hex().encode('ascii')).hexdigest()[:24]
        return self.directory / (key + '.npz')

    def save(self, frequency, result):
        if self.certified and result.get('metadata', {}).get('mesh_convergence_certified') is not True:
            raise ValueError('An uncertified frequency cannot enter a certified checkpoint.')
        rows = result['samples']
        from ghost_backend.twod.samples import sample_columns
        packed = sample_columns(rows)
        columns = sorted(packed) if packed is not None else sorted(set(key for row in rows for key in row))
        arrays, encodings = {}, []
        for index,key in enumerate(columns):
            if packed is not None:
                arrays['c' + str(index)] = packed[key]
                arrays['p' + str(index)] = np.ones(len(rows), dtype=bool)
                encodings.append('scalar')
                continue
            values = [row.get(key) for row in rows]
            # Store numeric solver fields directly; JSON is only a fallback for
            # heterogeneous extension fields. No object-dtype arrays are used.
            if all(type(value) in (int, float, bool, str) for value in values) and len({type(value) for value in values}) == 1:
                arrays['c' + str(index)] = np.asarray(values)
                encodings.append('scalar')
            else:
                arrays['c' + str(index)] = np.asarray([_json(value) for value in values])
                encodings.append('json')
            arrays['p' + str(index)] = np.asarray([key in row for row in rows], dtype=bool)
        header = {key: value for key,value in result.items() if key not in ('samples', 'co_solved_samples')}
        record = dict(identity=self.identity, frequency=float(frequency), certified=self.certified,
                      columns=columns, encodings=encodings, result=header, co_solved='co_solved_samples' in result)
        if result.get('solver') == 'bor_mom_rcs' and record['co_solved']:
            # BoR public per-channel rows omit the combined view's labels.
            record['channel_labels'] = {pol: [key for key in ('polarization', 'polarization_internal')
                                               if len(values) and key in values[0]]
                                        for pol, values in result['co_solved_samples'].items()}
        arrays['header'] = np.frombuffer(_json(record).encode('utf-8'), dtype=np.uint8)
        path = self._path(frequency)
        handle, temporary = tempfile.mkstemp(prefix='frequency-', suffix='.npz', dir=str(self.directory))
        try:
            with os.fdopen(handle, 'wb') as stream:
                np.savez_compressed(stream, **arrays)
                stream.flush()
                os.fsync(stream.fileno())
            digest = _sha(temporary)
            marker = dict(identity=self.identity, frequency=float(frequency), sha256=digest)
            handle, manifest = tempfile.mkstemp(prefix='digest-', suffix='.json', dir=str(self.directory))
            try:
                with os.fdopen(handle, 'w', encoding='utf-8') as stream:
                    stream.write(_json(marker))
                    stream.flush()
                    os.fsync(stream.fileno())
                # Both files are complete before either replaces a frequency saved earlier.
                os.replace(temporary, str(path))
                os.replace(manifest, str(path.with_suffix('.json')))
            finally:
                if os.path.exists(manifest):
                    os.unlink(manifest)
        finally:
            if os.path.exists(temporary):
                os.unlink(temporary)

    def load(self, frequency):
        path = self._path(frequency)
        try:
            marker = json.loads(path.with_suffix('.json').read_text(encoding='utf-8'))
            if marker != dict(identity=self.identity, frequency=float(frequency), sha256=_sha(path)):
                return None
            with np.load(str(path), allow_pickle=False) as data:
                record = json.loads(data['header'].tobytes().decode('utf-8'))
                if (record['identity'] != self.identity or record['frequency'] != float(frequency)
                        or record['certified'] != self.certified):
                    return None
                from ghost_backend.twod.samples import checkpoint_samples, SampleTable, SampleSelection
                rows = checkpoint_samples(data, record)
                for index,key in (() if rows is not None else enumerate(record['columns'])):
                    values, present = data['c'+str(index)], data['p'+str(index)]
                    if rows is None:
                        rows = [{} for _ in values]
                    if len(values) != len(rows) or len(present) != len(rows):
                        return None
                    for row,value,exists in zip(rows, values, present):
                        if exists:
                            row[key] = value.item() if record['encodings'][index] == 'scalar' else json.loads(str(value))
            result = record['result']
            result['samples'] = rows or []
            if self.certified and result.get('metadata', {}).get('mesh_convergence_certified') is not True:
                return None
            if (np.any(rows.data[:len(rows), 0] != float(frequency)) if isinstance(rows, SampleTable)
                    else any(float(row['frequency_ghz']) != float(frequency) for row in result['samples'])):
                return None
            if record['co_solved']:
                if isinstance(rows, SampleTable):
                    labels = rows.labels.get('polarization')
                    if labels is None:
                        return None
                    channel_rows = {}
                    for pol in ('VV', 'HH'):
                        table = rows
                        if 'channel_labels' in record:
                            allowed = record['channel_labels'][pol]
                            table = SampleTable(rows.data, len(rows), fields=rows.fields,
                                labels={key: value for key, value in rows.labels.items() if key in allowed})
                        channel_rows[pol] = SampleSelection(table, np.flatnonzero(labels == pol))
                    result['co_solved_samples'] = channel_rows
                else:
                    result['co_solved_samples'] = {pol: [row for row in result['samples'] if row['polarization'] == pol]
                                                   for pol in ('VV', 'HH')}
                    if 'channel_labels' in record:
                        for pol, values in result['co_solved_samples'].items():
                            result['co_solved_samples'][pol] = [
                                {key: value for key, value in row.items()
                                 if key not in ('polarization', 'polarization_internal')
                                 or key in record['channel_labels'][pol]} for row in values]
            return result
        except (OSError, ValueError, KeyError, TypeError, EOFError, zipfile.BadZipFile):
            return None

    def available(self, frequency):
        """Verify bytes and the result header without decoding sample columns.

        The full reader validates columns when publishing completed outputs.
        This keeps solve-time memory bounded to one frequency and eliminates
        the former second decompression of every reused result.
        """
        path = self._path(frequency)
        try:
            marker = json.loads(path.with_suffix('.json').read_text(encoding='utf-8'))
            if marker != dict(identity=self.identity, frequency=float(frequency), sha256=_sha(path)):
                return False
            with np.load(str(path), allow_pickle=False) as data:
                record = json.loads(data['header'].tobytes().decode('utf-8'))
                required = {'header'} | {'{}{}'.format(prefix, index)
                    for index in range(len(record['columns'])) for prefix in ('c', 'p')}
                return (record['identity'] == self.identity
                    and record['frequency'] == float(frequency)
                    and record['certified'] == self.certified
                    and len(record['encodings']) == len(record['columns'])
                    and required.issubset(data.files)
                    and (not self.certified or record['result'].get('metadata', {}).get(
                        'mesh_convergence_certified') is True))
        except (OSError, ValueError, KeyError, TypeError, EOFError, zipfile.BadZipFile):
            return False


def _retained_bytes(value, seen=None):
    """Conservative owned object/array size for exceptional unsaved results."""
    import sys
    seen = set() if seen is None else seen
    if id(value) in seen:
        return 0
    seen.add(id(value))
    total = sys.getsizeof(value)
    if isinstance(value, np.ndarray):
        return total + (_retained_bytes(value.base, seen) if value.base is not None else 0)
    if isinstance(value, dict):
        return total + sum(_retained_bytes(k, seen) + _retained_bytes(v, seen) for k, v in value.items())
    if isinstance(value, (list, tuple)):
        return total + sum(_retained_bytes(v, seen) for v in value)
    if type(value).__module__ == 'ghost_backend.twod.samples':
        return total + _retained_bytes(vars(value), seen)
    return total


def _retained_sweep_bytes(frequencies, *, standard_bistatic):
    """Size public fixed-schema rows without an identity set for every sample scalar."""
    if not standard_bistatic:
        return _retained_bytes(frequencies)

    import sys
    from ghost_backend.twod.samples import FIELDS
    seen = set()
    payload = 0
    for result in frequencies.values():
        # Ordinary bistatic rows come from append_bistatic_cut. The flattened
        # output references the same dictionaries as the two channel lists.
        flat = result.get('samples')
        channels = result.get('co_solved_samples', {})
        if type(flat) is not list or set(channels) != {'VV', 'HH'}:
            continue
        rows_by_channel = tuple(channels.values())
        if any(type(rows) is not list or not rows or
               rows[0].keys() != {*FIELDS, 'polarization', 'polarization_internal'}
               for rows in rows_by_channel):
            continue
        seen.add(id(flat))
        payload += sys.getsizeof(flat)
        for rows in rows_by_channel:
            seen.add(id(rows))
            payload += sys.getsizeof(rows) + _retained_bytes(rows[0], seen)
            # Each generated dictionary has the same keys. Charge all nine
            # numerical cells as separate floats, even the shared coordinates.
            per_row = sys.getsizeof(rows[0]) + len(FIELDS) * sys.getsizeof(0.)
            payload += (len(rows) - 1) * per_row
    # Compact tables, unrecognized layouts, metadata and any extra owners
    # retain their normal general-purpose size accounting.
    return payload + _retained_bytes(frequencies, seen)
