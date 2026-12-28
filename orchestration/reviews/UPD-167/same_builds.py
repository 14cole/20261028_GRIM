"""UPD-167: many vehicles built by the version before and by the new one, from the same files. No number, warning or refusal may change,
except the two notes that the update removes on purpose.

    python same_builds.py make CHECKOUT FOLDER [COUNT [SEED]]     the files of the parts, whole and with every kind of odd statement, and COUNT vehicles
    python same_builds.py build CHECKOUT FOLDER OUT               puts the vehicles together and builds them with this version (GRIM_Backend.assembly.headless)
    python same_builds.py compare OLD NEW [all]                   what differs; all: also the entries of the record that are gone

The body is the example rocket with fewer azimuths. Parts: the example's fasteners, a part that stays in place, the example's seam, and a gap
from two files. The odd files say other things about their time sign, phase, polarization, units and axes, or nothing at all, lack a channel,
a frequency or angles, hold samples that are no numbers, or come with a library record and a mesh registration beside them.
"""
import hashlib
import json
import os
import random
import re
import sys
import time
from pathlib import Path

import numpy as np

EXAMPLE = 'GRIM_Backend/assembly/example'


# ------------------------------------------------------------------ the files


def read(path):
    with np.load(path, allow_pickle=False) as archive:
        return {key: archive[key] for key in archive.files}


def text(value):
    return np.asarray(value)


def without(content, *keys):
    return {key: value for key, value in content.items() if key not in keys}


def units_of(content, **changes):
    units = json.loads(str(content['units']))
    units.update(changes)
    return {**content, 'units': text(json.dumps({key: value for key, value in units.items() if value is not None}))}


def cut(content, azimuths=None, elevations=None, frequencies=None, polarizations=None):
    """The same field with some of its samples only."""
    content = dict(content)
    for axis, (name, chosen) in enumerate((('azimuths', azimuths), ('elevations', elevations), ('frequencies', frequencies), ('polarizations', polarizations))):
        if chosen is not None:
            content[name] = content[name][chosen]
            content['rcs_complex'] = np.take(content['rcs_complex'], np.arange(content['rcs_complex'].shape[axis])[chosen], axis=axis)
    return content


def holes(content, value):
    content = dict(content)
    field = content['rcs_complex'].copy()
    field.reshape(-1)[7::53] = value
    content['rcs_complex'] = field
    return content


STATEMENTS = ('time_convention', 'polarization_basis', 'phase_reference', 'amplitude_convention', 'amplitude_version', 'complex_field_domain',
              'combine_role', 'assembly_angular_coordinate_contract', 'coherent_source_conventions_json', 'coherent_metadata_assumption_json',
              'operation_provenance_json', 'component_provenance_json', 'history', 'source_path', 'imaging_coordinate_convention',
              'solver_metadata_json', 'polarization_alias_primary', 'polarization_aliases_json', 'metadata_advisories_json')
RECORD = json.dumps({'schema': 'ghost.feature-library-manifest.v3', 'dataset_id': 'something else', 'host': {'material': 'PEC'}})


def odd(content):
    """One file, and the same field with other statements or with something missing."""
    phase = str(content.get('phase_reference', ''))
    return {
        'whole': content,
        'says nothing': without(content, *STATEMENTS),
        'time sign -': {**content, 'phase_reference': text(phase.replace('exp(+jwt)', 'exp(-jwt)'))},
        'time key -': {**content, 'time_convention': text('exp(-jwt)')},
        'time key +': {**content, 'time_convention': text('exp(+jwt)')},
        'V up': {**content, 'polarization_basis': text('grim_conic_spherical_vh_v1')},
        'other V/H': {**content, 'polarization_basis': text('VV/HH/VH')},
        'some basis': {**content, 'polarization_basis': text('slanted')},
        'cavity basis': {**content, 'polarization_basis': text('cavity theta/phi')},
        'other origin': {**content, 'phase_reference': text('origin=(1,2,3), convention=exp(+jwt)')},
        'no origin': without(content, 'phase_reference'),
        'other amplitude': {**content, 'amplitude_convention': text('volts')},
        'no amplitude': without(content, 'amplitude_convention', 'amplitude_version'),
        'other version': {**content, 'amplitude_version': text('1')},
        'other field': {**content, 'complex_field_domain': text('near field')},
        'power only': {**without(content, 'raw_complex_amplitude_preserved'), 'combine_role': text('incoherent')},
        'power-phase': {**content, 'rcs_domain': text('power-phase')},
        'decibels': {**content, 'power_domain': text('dB')},
        'other axes': {**content, 'assembly_angular_coordinate_contract': text('theta/phi')},
        'radians': units_of(content, azimuth='rad'),
        'other log unit': units_of(content, rcs_log_unit='dBsm' if 'dBke' in str(content['units']) else 'dBke'),
        'no log unit': units_of(content, rcs_log_unit=None, rcs_linear_quantity=None),
        'other angles': units_of(content, angular_coordinate_system='great circle'),
        'one frequency': cut(content, frequencies=slice(0, 1)),
        'last frequency': cut(content, frequencies=slice(-1, None)),
        'one channel': cut(content, polarizations=slice(0, 1)),
        'two channels': cut(content, polarizations=slice(0, 2)),
        'half the azimuths': cut(content, azimuths=slice(0, len(content['azimuths']) // 2)),
        'every other azimuth': cut(content, azimuths=slice(None, None, 2)),
        'low elevations': cut(content, elevations=slice(0, max(1, len(content['elevations']) // 2))),
        'high elevations': cut(content, elevations=slice(len(content['elevations']) // 3, None)),
        'no numbers': holes(content, np.nan),
        'zeros': holes(content, 0),
        'all zero': {**content, 'rcs_complex': np.zeros_like(content['rcs_complex'])},
        'a library record': {**content, 'feature_library_manifest_json': text(RECORD)},
        'a damaged record': {**content, 'feature_library_manifest_json': text('{not JSON')},
        'turned': {**content, 'history': text('BoR monostatic response | feature_sum radar-frame coherent axis_az=0 axis_el=0 roll=0')},
        'other text': {**content, 'history': text('exp(-jwt) theta/phi, incoherent, dBsm')},
    }


def files(checkout, folder):
    example = checkout / EXAMPLE
    body = cut(read(example / 'rocket.grim'), azimuths=slice(None, None, 5))
    fastener, seam = read(example / 'fastener.grim'), read(example / 'seam.grim')
    seam = without(seam, 'operation_provenance_json')                       # 800 KB of text
    inlet = {**body, 'rcs_complex': .1 * body['rcs_complex'][::-1], 'source_path': text('inlet.stl'),
             'history': text('inlet subtracted | feature_sum radar-frame coherent axis_az=90 axis_el=0 roll=0')}
    with_gap = {**seam, 'rcs_complex': seam['rcs_complex'] + 1., 'source_path': text('gap_with.geo')}
    without_gap = {**seam, 'rcs_complex': np.ones_like(seam['rcs_complex']), 'source_path': text('gap_without.geo')}
    names = {}
    for kind, content in (('body', body), ('fastener', fastener), ('inlet', inlet), ('seam', seam), ('with', with_gap), ('without', without_gap)):
        (folder / kind).mkdir(parents=True)
        for number, (name, changed) in enumerate(odd(content).items()):
            path = folder / kind / f'{kind}_{number:02d}.grim'
            with open(path, 'wb') as file:                                  # NumPy adds .npz to other names
                np.savez(file, **changed)
            names.setdefault(kind, {})[name] = str(path)
        beside = Path(names[kind]['other text'])
        beside.with_name(beside.name + '.feature.json').write_text(RECORD, encoding='utf-8')
    mesh = (example / 'rocket.stl').read_bytes()
    (folder / 'mesh').mkdir()
    for name in ('rocket.stl', 'registered.stl'):
        (folder / 'mesh' / name).write_bytes(mesh)
    (folder / 'mesh' / 'registered.stl.assembly.json').write_text(json.dumps({'schema': 'ghost.assembly-surface-binding.v1', 'base': 'other'}), encoding='utf-8')
    names['mesh'] = {name: str(folder / 'mesh' / name) for name in ('rocket.stl', 'registered.stl')}
    return names


# ------------------------------------------------------------------ the vehicles

RADIUS = 3.                     # inches, of the example's tube; it is straight from about y = -10 to 13


def point_csv(dice, path):
    columns = ['name', 'x', 'y', 'z'] if dice.random() < .7 else ['x', 'y', 'z']
    angle, normal = dice.random() < .4, dice.random() < .25
    off = dice.choice([0, 0, 0, .001, .03, .2, -.1])
    rows = []
    for number in range(dice.randint(1, 9)):
        around, along = np.radians(dice.choice([0, 30, 90, 137.5, 180, 270, 311])), dice.uniform(-9, 12)
        row = {'name': f'bolt {number + 1}', 'x': (RADIUS + off) * np.cos(around), 'y': along, 'z': (RADIUS + off) * np.sin(around),
               'angle': dice.choice([0, 45, 90, 200]), 'nx': np.cos(around), 'ny': 0, 'nz': np.sin(around)}
        if normal and dice.random() < .1:
            row['nx'] = -row['nx']
        rows.append(row)
    if dice.random() < .08:
        rows.append(dict(rows[0]))                                          # a name twice, a place twice
    columns = columns + ['angle'] * angle + ['nx', 'ny', 'nz'] * normal
    path.write_text('\n'.join([','.join(columns), *(','.join(row[key] if key == 'name' else f'{row[key]:.6g}' for key in columns) for row in rows)]) + '\n', encoding='utf-8')


def line_csv(dice, path):
    off = dice.choice([0, 0, 0, .001, .03, .2])
    rows = []
    for number in range(dice.randint(1, 3)):
        name, radius = f'seam {number + 1}', RADIUS + off
        if dice.random() < .5:                                              # along the tube
            around = np.radians(dice.choice([0, 45, 90, 200, 270]))
            steps = np.linspace(dice.uniform(-9, 0), dice.uniform(3, 12), dice.randint(2, 5))
            rows += [(name, radius * np.cos(around), y, radius * np.sin(around)) for y in (steps if dice.random() < .7 else steps[::-1])]
        elif dice.random() < .7:                                            # around a part of it
            steps, y = np.radians(np.linspace(dice.uniform(0, 90), dice.uniform(120, 300), dice.randint(3, 12))), dice.uniform(-8, 10)
            rows += [(name, radius * np.cos(each), y, radius * np.sin(each)) for each in steps]
        else:                                                               # a door
            low, high, start, end = np.radians(20), np.radians(70), dice.uniform(-8, 0), dice.uniform(2, 10)
            rows += [(name, radius * np.cos(a), y, radius * np.sin(a)) for a, y in ((low, start), (high, start), (high, end), (low, end), (low, start))]
    named = dice.random() < .85 or len({row[0] for row in rows}) > 1
    lines = ['line,x,y,z' if named else 'x,y,z'] + [','.join([row[0]] * named + [f'{value:.6g}' for value in row[1:]]) for row in rows]
    path.write_text('\n'.join(lines) + '\n', encoding='utf-8')


def vehicles(folder, names, count, seed):
    dice = random.Random(seed)
    odd_ones = list(names['body'])
    # every odd file once as the body, as a part and as a line, then random vehicles
    plans = [(kind, name) for kind in ('body', 'fastener', 'inlet', 'seam', 'with', 'without') for name in odd_ones]
    plans += [('random', '')] * max(0, count - len(plans))
    result = []

    def pick(kind, plan, chance=.12):
        if plan[0] == kind:
            return names[kind][plan[1]]
        return names[kind]['whole' if plan[0] != 'random' or dice.random() > chance else dice.choice(odd_ones)]

    (folder / 'points').mkdir()
    for number, plan in enumerate(plans):
        parts = []
        for place, kind in enumerate(dice.sample(['fastener', 'inlet', 'seam', 'gap', 'fastener', 'seam'], dice.randint(1, 3))):
            parts.append(kind)
        if plan[0] in ('fastener', 'inlet', 'seam') and plan[0] not in parts:
            parts.append(plan[0])
        if plan[0] in ('with', 'without') and 'gap' not in parts:
            parts.append('gap')
        entries = []
        for place, kind in enumerate(parts):
            mirror = dice.choice([False, False, False, 'x', 'y', 'z'])
            csv = folder / 'points' / f'v{number}_{place}.csv'
            if kind == 'fastener':
                point_csv(dice, csv)
                entries.append(dict(what='3d', response=pick('fastener', plan), points=str(csv), name=f'bolts {place}', mirror=mirror,
                                    onto_surface=dice.random() < .3, stand_up=dice.random() < .15))
            elif kind == 'inlet':
                entries.append(dict(what='3d', response=pick('inlet', plan), points='', name=f'inlet {place}'))
            else:
                line_csv(dice, csv)
                entries.append(dict(what='line', response=pick('with' if kind == 'gap' else 'seam', plan), points=str(csv), name=f'line {place}', mirror=mirror,
                                    without=pick('without', plan) if kind == 'gap' else '', flip_drawing=dice.random() < .3,
                                    correct_slant=dice.random() < .4, onto_surface=dice.random() < .3))
        values = {}
        if plan[0] == 'random':
            for key, choices in (('study_frequencies_ghz', [[2.], [3.], [2., 3.], [2.5]]), ('study_azimuths_deg', [[0., 90., 180.], [45.], [7.]]),
                                 ('study_elevations_deg', [[0.], [15., 30.]]), ('skin_tol_m', [1e-5, 5e-3]), ('normal_tol_deg', [2., 60.]),
                                 ('skin_phase_tol_deg', [1., 60.]), ('shadow_bias_m', [0., 1e-3]), ('body_turn_deg', [-90., 0., 12.])):
                if dice.random() < .1:
                    values[key] = dice.choice(choices)
        result.append(dict(
            plan=list(plan), body=pick('body', plan), mesh=names['mesh']['registered.stl' if dice.random() < .1 else 'rocket.stl'] if dice.random() < .97 else '',
            units='inches' if dice.random() < .96 else dice.choice(['meters', 'millimeters', 'feet']), flip_normals=dice.random() < .04,
            shadow=dice.random() < .7, parts=entries, values=values, again=dice.random() < .06))
    (folder / 'vehicles.json').write_text(json.dumps(result, indent=1), encoding='utf-8')
    return result


# ------------------------------------------------------------------ building


def flat(value, path=''):
    """Every entry of a record as path: value; numbers of list places are left out of the path."""
    if isinstance(value, dict):
        for key, inner in value.items():
            yield from flat(inner, f'{path}/{key}')
    elif isinstance(value, list):
        for inner in value:
            yield from flat(inner, f'{path}[]')
    else:
        yield path, value


def content_of(path):
    """The checksum of every array of a result, and every entry of its texts."""
    arrays, texts = {}, {}
    for key, value in read(path).items():
        if value.dtype.kind in 'biufc':
            arrays[key] = [str(value.dtype), list(value.shape), hashlib.sha256(value.tobytes()).hexdigest()]
        else:
            said = str(value) if value.size == 1 else json.dumps([str(each) for each in value.reshape(-1)])
            try:
                parsed = json.loads(said)
            except ValueError:
                parsed = said
            for where, each in flat(parsed, key):
                texts.setdefault(where, []).append(each)
    return arrays, texts


def one(vehicle, out, kept, short):
    from GRIM_Backend.assembly import headless

    told = {}
    try:
        made = headless.Vehicle(vehicle['body'], vehicle['mesh'], units=vehicle['units'], flip_normals=vehicle['flip_normals'], shadow=vehicle['shadow'])
        told['said'] = []
        for part in vehicle['parts']:
            try:
                if part['what'] == '3d':
                    more = {key: part[key] for key in ('mirror', 'onto_surface', 'stand_up') if key in part}
                    told['said'].append(short(made.add_3d_part(part['response'], part['points'], name=part['name'], **more)))
                else:
                    told['said'].append(short(made.add_line(
                        part['response'], part['points'], name=part['name'], without_gap=part['without'], mirror=part['mirror'],
                        flip_drawing=part['flip_drawing'], correct_slant=part['correct_slant'], onto_surface=part['onto_surface'])))
            except Exception as problem:
                told['said'].append(short(f'REFUSED {type(problem).__name__}: {problem}'))
        for key, value in vehicle['values'].items():
            setattr(made.values, key, tuple(value) if isinstance(value, list) else value)
        output = out / 'built.grim'
        recipe = made.save(output.with_suffix('.assembly.json'), output=output)
        prepared = headless.prepare_recipe(recipe)
        told['warnings'] = [short(each) for each in prepared.validation_warnings if each not in prepared.record_notes]
        told['notes'] = [short(each) for each in prepared.record_notes]
        told['asked'] = prepared.review_required
        built = headless.run_recipe(recipe, acknowledge_warnings=True)
        for name, path in (('vehicle', built.output_path), ('parts', built.features_only_output_path)):
            told[name], told[f'{name} texts'] = content_of(path)
            kept[name] = read(path)['rcs_complex' if 'rcs_complex' in read(path) else 'rcs_phase']
        if vehicle['again']:                                                # the result as the body of another vehicle
            for label, body in (('again', built.output_path), ('again, parts', built.features_only_output_path)):
                more = headless.Vehicle(body, vehicle['mesh'], units=vehicle['units'])
                part = next(each for each in vehicle['parts'] if each['points'])
                (more.add_3d_part if part['what'] == '3d' else more.add_line)(part['response'], part['points'], name=part['name'])
                try:
                    second = more.build(out / 'second.grim', acknowledge_warnings=True)
                    told[label] = content_of(second.output_path)[0]
                except Exception as problem:
                    told[label] = short(f'REFUSED {type(problem).__name__}: {problem}')
    except Exception as problem:
        told['refused'] = short(f'{type(problem).__name__}: {problem}')
    return told


def build(checkout, folder, out):
    sys.path[:0] = [str(checkout), str(checkout / 'tools' / 'GHOST')]
    out.mkdir(parents=True)
    listed = json.loads((folder / 'vehicles.json').read_text(encoding='utf-8'))
    results, fields, begun = [], {}, time.perf_counter()
    for number, vehicle in enumerate(listed):
        place, kept = out / f'v{number}', {}
        place.mkdir()

        def short(said, place=place):
            said = str(said).replace(str(place), '<out>').replace(str(folder), '<files>')
            return re.sub(r'grim_vehicle_\w+', 'grim_vehicle', said)

        results.append(one(vehicle, place, kept, short))
        fields.update({f'{number} {name}': value for name, value in kept.items()})
        for path in place.iterdir():
            path.unlink()
        place.rmdir()
    seconds = time.perf_counter() - begun
    (out / 'results.json').write_text(json.dumps(dict(seconds=seconds, results=results), indent=1), encoding='utf-8')
    np.savez(out / 'fields.npz', **fields)
    refused = sum('refused' in each for each in results)
    print(f'{len(results)} vehicles in {seconds:.0f} s, {len(results) - refused} built, {refused} refused')


# ------------------------------------------------------------------ comparing

GONE = ('library record', 'share units, axes and origin', 'the same units, axes and origin')
RECORDS = ('The library record of ', 'The record that ties the mesh to the body file ')        # said of files that no longer count
PASSING = re.compile(r'time|date|created|elapsed|sha256|digest|uuid|path|host|seconds|pid', re.I)


# UPD-169 put a check box and boxes under Advanced in the place of the window of Response model
RENAMED = {'and Correct slanted looks under its Response model should be on.': 'and "Bare metal: correct slanted looks" should be checked.',
           'and Correct slanted looks under the Response model of each should be on.': 'and "Bare metal: correct slanted looks" should be checked.',
           'Set the fade to 0 under its Response model unless': 'Set it to 0 under Advanced unless'}
renamed = {}


def with_new_names(value, there):
    """The old texts with the new names of these controls, where the new version has them."""
    if isinstance(value, str):
        for name, now in RENAMED.items():
            if name in value and value.replace(name, now) in there:
                renamed[now] = renamed.get(now, 0) + 1
                return value.replace(name, now)
        return value
    return [with_new_names(each, there) for each in value] if isinstance(value, list) else value


def compare(old, new, everything=False):
    before, after = (json.loads((each / 'results.json').read_text(encoding='utf-8')) for each in (old, new))
    fields = [np.load(each / 'fields.npz') for each in (old, new)]
    records, listed, wrong, gone, texts, counts = 0, [before['results'], after['results']], [], {}, {}, dict(built=0, refused=0, warnings=0, notes=0, said=0, again=0)
    for number, (was, now) in enumerate(zip(*listed)):
        for key in ('refused', 'said', 'warnings', 'asked', 'again', 'again, parts'):
            if key in ('said', 'warnings', 'asked') and was.get(key) is not None:
                was = {**was, key: with_new_names(was[key], now.get(key) or [])}
            if key == 'warnings' and was.get(key) is not None:
                about = [each for each in was[key] if each.startswith(RECORDS)]
                records += len(about)
                was = {**was, key: [each for each in was[key] if each not in about]}
            if was.get(key) != now.get(key):
                wrong.append(f'vehicle {number}: {key}: {was.get(key)!r} -> {now.get(key)!r}')
        for each in was.get('notes', []):
            if each not in now.get('notes', []):
                gone[each] = gone.get(each, 0) + 1
        for each in now.get('notes', []):
            if each not in was.get('notes', []):
                wrong.append(f'vehicle {number}: a new note: {each!r}')
        for name in ('vehicle', 'parts'):
            if was.get(name) != now.get(name):
                differing = [key for key in {**(was.get(name) or {}), **(now.get(name) or {})} if (was.get(name) or {}).get(key) != (now.get(name) or {}).get(key)]
                size = ''
                if f'{number} {name}' in fields[0] and f'{number} {name}' in fields[1]:
                    a, b = fields[0][f'{number} {name}'], fields[1][f'{number} {name}']
                    size = f', field apart by {np.nanmax(np.abs(a - b)) / np.nanmax(np.abs(a)):.1e}' if a.shape == b.shape else f', shapes {a.shape} {b.shape}'
                wrong.append(f'vehicle {number}: {name}: other arrays {differing}{size}')
            a, b = was.get(f'{name} texts') or {}, now.get(f'{name} texts') or {}
            for key in {**a, **b}:
                if a.get(key) != b.get(key) and not PASSING.search(key):
                    kind = 'gone' if key not in b else 'new' if key not in a else 'changed'
                    texts.setdefault((kind, key), [0, a.get(key), b.get(key)])[0] += 1
        counts['built'] += 'vehicle' in was
        counts['refused'] += 'refused' in was
        for key in ('warnings', 'notes', 'said'):
            counts[key] += len(was.get(key) or [])
        counts['again'] += sum(key in was for key in ('again', 'again, parts'))
    print(f'{len(listed[0])} vehicles, {before["seconds"]:.0f} s before and {after["seconds"]:.0f} s now; ' + ', '.join(f'{value} {key}' for key, value in counts.items()))
    print(f'{records} warnings about a library record or a mesh registration are gone, as announced')
    for name, count in renamed.items():
        print(f'{count} warnings have other words, as announced: … {name}')
    different = {kind: len({text for each in listed[0] for text in (each.get(kind) or [])}) for kind in ('warnings', 'notes', 'said')}
    print('different texts:', different, 'and', len({each['refused'] for each in listed[0] if 'refused' in each}), 'refusals')
    for note, count in sorted(gone.items(), key=lambda each: -each[1]):
        expected = any(part in note for part in GONE)
        if not expected:
            wrong.append(f'a note is gone from {count} vehicles: {note!r}')
        if expected and len([each for each in gone if any(part in each for part in GONE)]) < 8 or everything:
            print(f'      a note that is gone from {count} vehicles{", as announced" if expected else ""}: {note[:230]!r}')
    for (kind, key), (count, a, b) in sorted(texts.items()):
        if everything or kind != 'gone':
            print(f'      record {kind} in {count}: {key}: {str(a)[:160]} -> {str(b)[:160]}')
    if not everything:
        print('      entries of the record that are gone:', sorted({key.split("/")[-1] for kind, key in texts if kind == 'gone'}))
    if everything:
        for kind in ('refused', 'warnings', 'said'):
            count = {}
            for each in listed[1]:
                for said in ([each[kind]] if kind == 'refused' and kind in each else each.get(kind) or [] if kind != 'refused' else []):
                    if kind != 'said' or 'REFUSED' in said:
                        said = re.sub(r"<\w+>/\S+|'[^']*'|[-+]?\d[\d.,e+-]*", '…', said)
                        count[said] = count.get(said, 0) + 1
            print(f'--- {kind}: {len(count)} kinds')
            for said, number in sorted(count.items(), key=lambda each: -each[1]):
                print(f'      {number:5d}  {said[:260]}')
    for each in wrong:
        print('WRONG', each[:900])
    print(f'=== {len(wrong)} WRONG')
    return 1 if wrong else 0


if __name__ == '__main__':
    what, given = sys.argv[1], [Path(each).resolve() for each in sys.argv[2:4]]
    if what == 'make':
        place = given[1]
        place.mkdir(parents=True)
        made = vehicles(place, files(given[0], place), int(sys.argv[4]) if len(sys.argv) > 4 else 300, int(sys.argv[5]) if len(sys.argv) > 5 else 1)
        print(len(made), 'vehicles')
    elif what == 'build':
        os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
        build(*given, Path(sys.argv[4]).resolve())
    else:
        sys.exit(compare(*given, everything='all' in sys.argv[4:]))
