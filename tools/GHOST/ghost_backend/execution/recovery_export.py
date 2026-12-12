"""Join verified single-frequency exports without retaining a whole field grid."""
import base64
from functools import partial
import json
import os
from pathlib import Path
import shutil
import uuid
import zipfile

import numpy as np
from ghost_backend.execution.recovery import CUT_SCHEMA, RecoveryRun, sha

GRID_KEYS = {'rcs_power', 'rcs_phase', 'rcs_amp_real', 'rcs_amp_imag', 'rcs_complex',
             'combination_estimate_power'}
BODY_KEYS = {'body_model_amp_vv_real', 'body_model_amp_vv_imag',
             'body_model_amp_hh_real', 'body_model_amp_hh_imag'}


def _write_array(archive, name, value):
    with archive.open(name+'.npy', 'w', force_zip64=True) as stream:
        np.lib.format.write_array(stream, np.asarray(value), allow_pickle=False)


def _write_text_file(archive, name, path):
    # UTF-32 matches NumPy's little-endian Unicode scalar storage. The JSON is
    # built on disk, so sample diagnostics need not form one giant Python str.
    size = path.stat().st_size
    with archive.open(name+'.npy', 'w', force_zip64=True) as stream:
        np.lib.format.write_array_header_2_0(stream, dict(descr='<U'+str(size//4),
                                                       fortran_order=False, shape=()))
        with path.open('rb') as source:
            shutil.copyfileobj(source, stream, 1024*1024)


def _metadata_file(paths, result, path, bor, shared_metadata=None):
    from ghost_backend.io.grim import _json_safe
    encoder = json.JSONEncoder(sort_keys=True, separators=(',', ':'), ensure_ascii=False, allow_nan=False)
    def envelope(p):
        with np.load(p, allow_pickle=False) as values:
            return json.loads(str(values['solver_metadata_json']))
    first = envelope(paths[0])
    with path.open('w', encoding='utf-32-le', newline='') as stream:
        def write(value):
            for piece in encoder.iterencode(_json_safe(value)):
                stream.write(piece)
        stream.write('{')
        for index, key in enumerate(sorted(first)):
            if index: stream.write(',')
            write(key); stream.write(':')
            if key == 'metadata' and bor:
                stream.write('{"co_solved_polarizations":["VV","HH"],"per_frequency":{')
                for file_index, p in enumerate(paths):
                    for entry_index, (frequency, value) in enumerate(envelope(p)['metadata']['per_frequency'].items()):
                        if file_index or entry_index: stream.write(',')
                        write(frequency);stream.write(':');write(value)
                stream.write('},"run_recovery":');write(result['metadata']['run_recovery'])
                execution = result['metadata'].get('frequency_execution', {})
                if execution.get('memory_deferrals'):
                    stream.write(',"frequency_execution":');write(execution)
                for extra in ('partial_result','remaining_frequencies_ghz','requested_frequency_count'):
                    if extra in result['metadata']:
                        stream.write(',');write(extra);stream.write(':');write(result['metadata'][extra])
                stream.write('}')
            elif key == 'metadata' and shared_metadata is not None:
                with shared_metadata.open('r', encoding='utf-8') as source:
                    shutil.copyfileobj(source, stream, 64*1024)
            elif key == 'metadata':
                write(result['metadata'])
            elif key == 'sample_diagnostics':
                stream.write('[');count=0
                for part, p in enumerate(paths):
                    source = first if part == 0 else envelope(p)
                    rows = source.get(key) or []
                    if shared_metadata is not None and rows:
                        # Validated format-2 records are already JSON-safe.
                        if source.get('incidence_angle_deg') != first.get('incidence_angle_deg'):
                            raise ValueError('Incidence differs across frequency files.')
                        for start in range(0, len(rows), 512):
                            if count:
                                stream.write(',')
                            stream.write(encoder.encode(rows[start:start+512])[1:-1])
                            count += 1
                    else:
                        for row in rows:
                            if count:
                                stream.write(',')
                            write(row)
                            count += 1
                stream.write(']')
            else:
                write(first[key])
        stream.write('}')


def _inputs_file(run, path):
    with path.open('w', encoding='utf-32-le', newline='') as stream:
        stream.write('{"manifest":')
        json.dump(run.manifest, stream, sort_keys=True)
        stream.write(',"files_base64":{')
        for index, name in enumerate(run.manifest['input_files']):
            if index:stream.write(',')
            json.dump(name,stream);stream.write(':')
            json.dump(base64.b64encode((run.directory/'inputs'/name).read_bytes()).decode('ascii'),stream)
        stream.write('}}')


def _write_run_metadata(archive, paths, result, run, workspace):
    metadata = workspace/'metadata.utf32'
    _metadata_file(paths, result, metadata, run.manifest['solver_kind'] == 'bor')
    _write_text_file(archive, 'solver_metadata_json', metadata)
    inputs = workspace/'inputs.utf32'
    _inputs_file(run, inputs)
    _write_text_file(archive, 'recovery_inputs_json', inputs)


def _verified_cuts(run, frequency, suffixes, work):
    """Use only current-schema files made from this run's verified checkpoint.

    Copy first so changes to a visible completed file during publication
    cannot affect the verified bytes. An old or damaged cache is disposable.
    """
    checkpoint = run.store._path(frequency)
    try:
        index = json.loads(checkpoint.with_suffix('.cuts.json').read_text(encoding='utf-8'))
        names = [f'{checkpoint.stem}_{suffix}.grim' for suffix in suffixes.values()]
        if (index['schema'] != CUT_SCHEMA or index['identity'] != run.store.identity
                or index['checkpoint'] != sha(checkpoint) or set(index['files']) != set(names)):
            return None
        copies = []
        for name in names:
            path = work / name
            shutil.copyfile(run.directory/'completed'/name, path)
            if sha(path) != index['files'][name]:
                return None
            copies.append(path)
        return copies
    except (OSError, KeyError, TypeError, ValueError):
        return None


def join_frequency_files(paths, output, result, run, workspace, *, metadata_archive=None,
                         provenance=None, inputs_archive=None):
    """Stream frequency planes into Fortran-order NPY entries inside GRIM."""
    with np.load(paths[0], allow_pickle=False) as data:
        keys = data.files
        reference = {key:data[key] for key in keys if key not in GRID_KEYS|BODY_KEYS|{'solver_metadata_json'}}
        grids = {key:(data[key].shape, data[key].dtype) for key in keys if key in GRID_KEYS|BODY_KEYS}
    frequencies = []
    for path in paths:
        with np.load(path,allow_pickle=False) as values:
            if set(values.files) != set(keys):
                raise ValueError('Frequency exports have different fields.')
            if len(values['frequencies']) != 1:
                raise ValueError('Expected one frequency in each intermediate export.')
            frequencies.append(float(values['frequencies'][0]))
            for key,value in reference.items():
                if provenance and key in provenance:
                    continue  # Replaced with the final publication's provenance below.
                if key == 'requested_radar_grid_json':
                    declared = json.loads(str(values[key]))
                    expected = json.loads(str(value))
                    if declared.pop('frequencies_ghz') != [frequencies[-1]]:
                        raise ValueError('Radar-grid metadata disagrees with its frequency.')
                    expected.pop('frequencies_ghz')
                    if declared != expected:
                        raise ValueError('Frequency exports disagree on radar-grid settings.')
                    continue
                if key != 'frequencies' and not np.array_equal(values[key],value):
                    raise ValueError('Frequency exports disagree on '+key)
            for key,(shape,dtype) in grids.items():
                value=values[key]
                if value.shape != shape or value.dtype != dtype:
                    raise ValueError('Frequency exports disagree on '+key+' dimensions or precision.')
    if provenance:
        reference.update(provenance)
    if frequencies != sorted(set(frequencies)):
        raise ValueError('Final export requires distinct, sorted frequencies.')
    if 'requested_radar_grid_json' in reference:
        declared = json.loads(str(reference['requested_radar_grid_json']))
        declared['frequencies_ghz'] = frequencies
        reference['requested_radar_grid_json'] = np.asarray(json.dumps(
            declared, sort_keys=True, separators=(',', ':')))
    with open(output,'w+b') as handle:
        base_archive = metadata_archive or inputs_archive
        if base_archive is not None:
            with base_archive.open('rb') as source:
                shutil.copyfileobj(source, handle, 1024*1024)
        mode = 'w' if base_archive is None else 'a'
        with zipfile.ZipFile(handle,mode,compression=zipfile.ZIP_DEFLATED,allowZip64=True) as archive:
            for key,value in reference.items():
                _write_array(archive,key,np.asarray(frequencies,dtype=value.dtype) if key=='frequencies' else value)
            for key,(shape,dtype) in grids.items():
                axis=2 if key in GRID_KEYS else 1
                expected_ndim=4 if key in GRID_KEYS else 2
                if len(shape)!=expected_ndim or shape[axis]!=1:
                    raise ValueError('Unsupported frequency-grid layout: '+key)
                target=list(shape);target[axis]=len(frequencies)
                with archive.open(key+'.npy','w',force_zip64=True) as stream:
                    np.lib.format.write_array_header_2_0(stream,dict(descr=np.lib.format.dtype_to_descr(dtype),
                                                                    fortran_order=True,shape=tuple(target)))
                    for polarization in range(shape[3] if axis==2 else 1):
                        for path in paths:
                            with np.load(path,allow_pickle=False) as values:
                                grid=values[key]
                                plane=grid[:,:,0,polarization] if axis==2 else grid[:,0]
                                stream.write(plane.tobytes(order='F'))
            if inputs_archive is not None:
                path = workspace/'metadata.utf32'
                _metadata_file(paths, result, path, False, workspace/'run_metadata.json')
                _write_text_file(archive, 'solver_metadata_json', path)
            elif metadata_archive is None:
                _write_run_metadata(archive, paths, result, run, workspace)
        handle.flush();os.fsync(handle.fileno())
    # CRC validation streams each member; checking headers avoids loading the
    # combined grids back into RAM just to verify their shapes.
    with zipfile.ZipFile(output) as archive:
        if archive.testzip() is not None:
            raise IOError('Final GRIM archive failed its integrity check.')
        for key,(shape,dtype) in grids.items():
            with archive.open(key+'.npy') as stream:
                np.lib.format.read_magic(stream)
                actual_shape,_,actual_dtype=np.lib.format.read_array_header_2_0(stream)
            target=list(shape);target[2 if key in GRID_KEYS else 1]=len(frequencies)
            if actual_shape!=tuple(target) or actual_dtype!=dtype:
                raise IOError('Final GRIM array header mismatch: '+key)


def export_run(result, output_paths, export_frequency=None, *, source_path='', history='', context=None):
    """Export this run only, transactionally, then record verified final files."""
    from ghost_backend.geometry.io import AtomicFileTransaction
    run=RecoveryRun.open(result['_recovery_run'])
    run.verify_inputs()
    frequencies=sorted(set(run.completed()))
    expected=result['metadata']['run_recovery']['completed']
    if not frequencies or expected!=sum(f in frequencies for f in run.manifest['frequencies_ghz']):
        raise IOError('Recovery outputs changed since this result was opened. Open recovery again.')
    # Final outputs must outlive automatic removal of their recovery folder.
    for output in output_paths:
        if Path(output).resolve().is_relative_to(run.directory.resolve()):
            raise ValueError('Choose a final output location outside the run recovery folder.')
    work=run.directory/('export_'+uuid.uuid4().hex)
    work.mkdir()
    transaction=AtomicFileTransaction()
    try:
        standard_writer = export_frequency is None
        if standard_writer:
            from ghost_backend.io.solver_export import export_solver_result
            export_frequency = partial(export_solver_result, source_path=source_path, history=history, context=context)
        from ghost_backend.io.grim import _resolve_grim_format_version, incidence_suffixes
        suffixes = {}
        if (standard_writer and run.manifest['solver_kind'] == '2d'
                and result.get('scattering_mode') == 'bistatic' and _resolve_grim_format_version() == 2):
            angles = run.request()['arguments'].get('incidence_angles_deg')
            if angles is not None:
                suffixes = incidence_suffixes(angles)
                if len(suffixes) != len(output_paths):
                    raise ValueError('Expected one output file per incident angle.')
        parts=[]
        for index,frequency in enumerate(frequencies):
            if suffixes:
                cached = _verified_cuts(run, frequency, suffixes, work)
                if cached is not None:
                    parts.append(cached)
                    continue
            single=run.load(frequency)
            paths=export_frequency(single,str(work/('frequency_{:06d}.grim'.format(index))))
            if len(paths)!=len(output_paths):
                raise ValueError('Frequency exports do not share the same incidence files.')
            parts.append(paths)
            del single
        join_options = {}
        if (standard_writer and len(output_paths) > 1 and result.get('scattering_mode') == 'bistatic'
                and _resolve_grim_format_version() == 1):
            # Only the legacy writer shares the same diagnostics across cuts.
            # Format 2 must join each incidence's own rows across frequencies.
            shared = work/'shared_metadata.zip'
            with zipfile.ZipFile(shared, 'w', compression=zipfile.ZIP_DEFLATED) as archive:
                _write_run_metadata(archive, [paths[0] for paths in parts], result, run, work)
            join_options['metadata_archive'] = shared
        elif suffixes:
            # Every cut is standalone. Compress common recovery inputs once
            # and stream the same run summary into each distinct envelope.
            from ghost_backend.io.grim import _json_safe
            with (work/'run_metadata.json').open('w', encoding='utf-8') as stream:
                json.dump(_json_safe(result['metadata']), stream, sort_keys=True,
                          separators=(',', ':'), ensure_ascii=False, allow_nan=False)
            inputs = work/'inputs.utf32'
            _inputs_file(run, inputs)
            shared = work/'shared_inputs.zip'
            with zipfile.ZipFile(shared, 'w', compression=zipfile.ZIP_DEFLATED) as archive:
                _write_text_file(archive, 'recovery_inputs_json', inputs)
            join_options['inputs_archive'] = shared
        records=[]
        angles = list(suffixes)
        for index,output in enumerate(output_paths):
            if suffixes:
                join_options['provenance'] = dict(source_path=source_path,
                    history=(history + f' | theta_inc_deg={angles[index]!r}').strip(' |'))
            joined=work/('joined_{:06d}.grim'.format(index))
            join_frequency_files([p[index] for p in parts],joined,result,run,work, **join_options)
            transaction.stage_copy(joined,output)
            records.append(dict(path=str(Path(output).resolve()),sha256=sha(joined)))
        transaction.publish()
        for item in records:
            if sha(item['path'])!=item['sha256']:
                raise IOError('Published GRIM file failed verification: '+item['path'])
        transaction.commit()
        complete=set(frequencies)==set(run.manifest['frequencies_ghz'])
        run.status('exported' if complete else 'partial_exported', exports=records)
        return [item['path'] for item in records]
    except BaseException:
        transaction.abort()
        raise
    finally:
        # Only this call's generated export workspace is removed; original
        # frequency records remain until final-output verification and release.
        target=work.resolve()
        if target.parent==run.directory.resolve() and target.name.startswith('export_'):
            shutil.rmtree(target,ignore_errors=True)
