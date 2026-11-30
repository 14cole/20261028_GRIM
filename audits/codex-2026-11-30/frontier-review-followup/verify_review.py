"""Recompute the five frontier-review decisions from extracted, phase-preserving fields."""

import argparse
import hashlib
import json
from pathlib import Path
from statistics import median

import numpy as np


POLARIZATIONS = ('TE', 'TM')
ANGLES = np.arange(0, 360, 2)
MODES = (8, 12, 16, 20, 24, 32, 40)
CLAUDE = Path('claude/audits/claude-2026-11-30/frontier-review/results')


def read_json(path):
    return json.loads(path.read_text())


def fields(path, prefix=''):
    with np.load(path, allow_pickle=False) as data:
        if 'angles' in data:
            np.testing.assert_array_equal(data['angles'], ANGLES)
        result = {p: data[prefix + p] for p in POLARIZATIONS}
    for value in result.values():
        assert value.shape == (180,) and np.iscomplexobj(value) and np.isfinite(value).all(), path
    return result


def difference(candidate, reference):
    """Largest absolute complex discrepancy, normalized by the peak in that channel."""
    return {p: float(np.max(abs(candidate[p] - reference[p])) / np.max(abs(reference[p])))
            for p in POLARIZATIONS}


def ladder(root):
    """Rebuild each gate from the actual degrees and local levels, then rescore every publication."""
    base = root / 'mapladder'
    counts = {}
    rows = []
    for target in (.001, .0001):
        accepted = wrong = refused = 0
        for case, freq in [('rep3',5), ('uniq3',5), ('mix5',5), ('near',5),
                           ('cluster7',5), ('cluster7',10), ('overlap',5)]:
            prefix = f'{case}_{freq}'
            directory = base / 'results' / f'{prefix}_{target:g}'
            job = read_json(directory / 'candidate.json')
            assert job['case'] == case and job['GHz'] == freq and job['target'] == target
            if case == 'overlap':
                assert not job['proposed'] and job['disk_gap_m'] < 0 and not job['gates']
                continue
            path = directory / 'fields.npz'
            previous_mode = None
            for gate in job['gates']:
                i, L = gate['local_level'], gate['L']
                j = MODES.index(L)
                def field(level, degree):
                    return fields(path, f'i{level}_L{degree}_')
                first, middle = field(i, MODES[j-2]), field(i, MODES[j-1])
                now = field(i, L)
                transitions = (difference(first, middle), difference(middle, now),
                               difference(field(i-1,L), now))
                largest = max(max(v.values()) for v in transitions)
                passed = largest <= target/3
                assert passed == gate['passes'] and previous_mode is None, (prefix, gate)
                if passed:
                    previous_mode = now
            assert (previous_mode is not None) == job['proposed']
            if previous_mode is None:
                refused += 1
                rows.append([prefix,target,'refused'])
                continue
            published = fields(path)
            assert all(np.array_equal(published[p],previous_mode[p]) for p in POLARIZATIONS)
            fine = '10_14' if case == 'cluster7' else '12_16'
            error = difference(published, fields(root / CLAUDE / 't2' / f'mono_{prefix}_{fine}.npz'))
            independent = difference(published, fields(base / 'native' / f'{prefix}_h10_d10/fields.npz'))
            if max(*error.values(), *independent.values()) <= target:
                accepted += 1
            else:
                wrong += 1
            rows.append([prefix,target,error,independent])
        counts[str(target)] = [accepted,wrong,refused]
    assert counts == {'0.001':[6,0,0],'0.0001':[5,0,1]}, counts
    return {'accurate_wrong_refused':counts,'published_error_claude_then_native':rows}


def twin(root):
    directory = root / 'twin/results'
    def read(name):
        return fields(directory / name / 'fields.npz')
    coarse, fine, reference = read('coarse'), read('fine'), read('ref3')
    change = difference(coarse, fine)
    truth = difference(fine, reference)
    cross = difference(read('trace8'), reference)
    actual = difference(read('actual-gap2'), reference)
    assert max(change.values()) < .0005 and .0012 < truth['TE'] < .0013
    assert truth['TE'] > difference(coarse,reference)['TE']
    assert max(cross.values()) < 2e-7 and max(actual.values()) < 2e-6
    for candidate, name in [(coarse, 'coarse'), (fine, 'fine')]:
        exact = fields(root / CLAUDE / 't1c' / f'twin_{name}.npz')
        assert max(difference(candidate, exact).values()) < 5e-13
    return {'coarse_to_fine':change, 'fine_vs_ref':truth, 'independent_ref_spread':cross,
            'two_gap_width_limit_from_solved_mesh':actual}


def connected(root):
    boundary = root / 'connected/results'
    volume = root / 'volume/results'
    ref = root / 'connected/reference'
    cases = {
        'held_at_exterior_resonance': ('exact-q8d8','held-star-local-p4-a12-d10','ref_star_8_12'),
        'twin': ('twin-q8d8','twin-local-p4-a12-d10','twin5_12_16'),
    }
    out = {}
    for name,(b,v,r) in cases.items():
        y,z,original = (fields(directory / (stem+'.npz')) for directory,stem in
                        [(boundary,b),(volume,v),(ref,r)])
        d1,d2,d3 = difference(y,original),difference(z,original),difference(y,z)
        assert max(*d1.values(),*d2.values(),*d3.values()) < 1e-4
        out[name] = {'boundary_vs_original':d1,'volume_vs_original':d2,'boundary_vs_volume':d3}
    negative = difference(fields(boundary/'direct-exact-q5d4.npz'), fields(ref/'ref_star_8_12.npz'))
    sq = fields(ref/'square_0_12_16.npz')
    on_square = {k:difference(fields(p),sq) for k,p in
                 [('boundary',boundary/'square-d8.npz'),('volume',volume/'square-p4-a12-d10.npz')]}
    assert min(negative.values()) > 1 and on_square['boundary']['TE'] > .5
    assert max(on_square['volume'].values()) < 2e-6
    out['direct_field_rows_at_exact_mode'] = negative
    out['separate_PEC_square'] = on_square
    return out


def arrays(root):
    directory = root / 'repeats/results'
    results = {}
    for case in ('repeat20','distinct20'):
        ref = fields(directory/f'{case}-ref3-ref.npz')
        out = {}
        for method in ('maps','shipping'):
            walls,rss,errors = [],[],[]
            trials = 3 if case == 'repeat20' else 1
            for n in range(1,trials+1):
                name = f'{case}-{method}-r{n}'
                host = read_json(directory/(name+'.host.json'))
                job = read_json(directory/(name+'.json'))
                assert host['exit'] == 0 and job['published']
                error = difference(fields(directory/(name+'.npz')), ref)
                assert max(error.values()) < .001
                errors.append(error)
                walls.append(host['launch_to_exit'])
                rss.append(host['process_tree_peak_MiB'])
            out[method] = {'wall_s':median(walls),'tree_MiB':median(rss),'errors':errors}
        out['speed_ratio'] = out['shipping']['wall_s']/out['maps']['wall_s']
        out['RAM_fraction_saved'] = 1 - out['maps']['tree_MiB']/out['shipping']['tree_MiB']
        if case == 'repeat20':
            assert out['speed_ratio'] > 50 and out['RAM_fraction_saved'] > .9
            again=fields(directory/'repeat20-maps_no_reuse-supplemental.npz')
            cached=fields(directory/'repeat20-maps-r1.npz')
            assert all(np.array_equal(cached[p],again[p]) for p in POLARIZATIONS)
        results[case] = out
    return results


def near_reference(root):
    directory = root/'nearref'
    target = fields(directory/'near-pair-5GHz-graded-reference.npz')
    corrected = {n:difference(fields(directory/f'replayed-maps/near-5-l19-s{n}-q32.npz'),target)
                 for n in (6,12,24,48)}
    for n in corrected:
        prior = fields(directory/f'archived-fields/near-5-l19-s{n}-q32.npz')
        newer = fields(directory/f'replayed-maps/near-5-l19-s{n}-q32.npz')
        assert all(np.array_equal(prior[p],newer[p]) for p in POLARIZATIONS)
    spread = difference(fields(directory/'results/trace-o10-d13-q48/fields.npz'),target)
    obsolete = difference(fields(directory/'archived-fields/near-5-fine-l0-s48-q48.npz'),target)
    assert corrected[24]['TE'] > 3e-5 > corrected[48]['TE']
    assert max(spread.values()) < 8e-9 < 2.4e-5 < obsolete['TE']
    return {'candidate_errors':corrected,'cross_method_difference':spread,'old_reference_error':obsolete}


def stock_airfoil(root):
    """Check the actual input bytes, native outputs, field conventions and volume comparisons."""
    base = root / 'airfoil_native'
    volume = root / 'volume'
    angles = np.arange(-90, 90)
    template = (base / 'inputs/airfoil.geo').read_bytes()
    assert template == (volume / 'inputs/airfoil.geo').read_bytes()
    assert hashlib.sha256(template).hexdigest() == 'b167517986a9d549b024b16f37c692e0ece3382bdcaaf35fe1a036a3c5a82d70'

    def read_grid(path):
        with np.load(path, allow_pickle=False) as data:
            if path.suffix == '.grim':
                np.testing.assert_array_equal(data['azimuths'].ravel(), angles)
                assert data['polarizations'].tolist() == ['VV', 'HH']
                raw = data['rcs_complex']
                assert raw.shape == (180, 1, 1, 2)
                out = {pol: raw[:,0,0,i] for i,pol in enumerate(POLARIZATIONS)}
            else:
                np.testing.assert_array_equal(data['angles'], angles)
                out = {pol: data[pol] for pol in POLARIZATIONS}
        assert all(a.shape == (180,) and np.iscomplexobj(a) and np.isfinite(a).all() for a in out.values())
        return out

    result = {}
    for ghz, stem, panels in [(5, '5-c5', 1936), (15, '15-c6', 4830)]:
        info = read_json(base / 'results' / (stem + '.json'))
        assert info['metadata']['quality_gate']['passed'] and info['metadata']['panel_count'] == panels
        native = read_grid(base / 'results' / (stem + '.npz'))
        release = read_grid(base / 'release' / f'airfoil{ghz}.grim')
        delta = difference(release, native)
        assert max(delta.values()) < 1e-5
        volume_rows = {f.stem: difference(read_grid(f), native) for f in
                       sorted((volume / 'results').glob(f'airfoil{ghz}-*.npz'))}
        if ghz == 5:
            assert max(volume_rows['airfoil5-p4-a6-d5-retry'].values()) < 6e-5
        else:
            assert min(volume_rows['airfoil15-p3-a4-d3-retry'].values()) > .0018
        result[str(ghz)] = {'release_vs_refined_native':delta, 'FEM_vs_refined_native':volume_rows}
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',type=Path,default=Path(__file__).resolve().parent)
    parser.add_argument('--output',type=Path,help='optionally save the JSON results')
    args = parser.parse_args()
    base = args.root.resolve()
    report = {f.__name__:f(base) for f in (ladder,twin,connected,arrays,near_reference,stock_airfoil)}
    text = json.dumps(report,indent=2,allow_nan=False)+'\n'
    if args.output:
        args.output.write_text(text)
    print(text,end='')
