"""Reconstruct raw leaf storage and bound a change of disk layout at fixed ranks."""
from argparse import ArgumentParser
from pathlib import Path

from .rocket_report import read


ROOT = Path('results')


def raw(r):
    d = r['details']
    h = d['hierarchy']
    assert h['dtype']=='complex64' and h['symmetric']
    assert not h['axial'].get('resident_matrix_bytes')
    io = h['scratch_io']
    displaced = h['displaced_factors']
    early = h['axial']['early_merge']
    cache = h.get('wave_cache') or {}
    assert io['live_bytes']==0 and not cache.get('evictions')
    # In these runs waves, displaced factors and deferred corners are all
    # written unencoded. The rest consists of strips and their replacements.
    available = io['written_bytes']-cache.get('bytes',0)-displaced['bytes']-displaced['deferred_bytes']
    raw = available
    for family in ['pack','triangle']:
        raw += io.get(family+'_input_bytes',0)-io.get(family+'_output_bytes',0)
    before = raw-early['output_bytes']
    after = raw-early['input_bytes']
    counts = d['sizes']
    leaves = 1<<h['depth']
    minimum = 0
    for n in counts:
        base,more = divmod(n,leaves)
        minimum += 8*((leaves-more)*base**2+more*(base+1)**2)
    if 'triangle_input_bytes' in io:
        full = io['triangle_input_bytes']
        assert full>=minimum
        assert full//2+4*sum(counts)==io['triangle_output_bytes']
    assert 0<minimum<=after<=before
    p = 100./128.
    # Half the leaves contribute an upper strip per level. Each strip
    # makes at most two encoded arrays. Allow an entire last group.
    pad = 100*len(counts)*h['depth']*leaves
    top = p*(before-minimum)+minimum/2+4*sum(counts)+pad
    # Previously merged assemblies can have fewer, but never more,
    # strips than the original leaves at a level.
    merged = p*(after-minimum)+minimum/2+4*sum(counts)+pad
    if not io.get('pack_input_bytes') and not io.get('triangle_input_bytes'):
        assert h['piece_bytes']>=after
    if not early['completed'] and io.get('pack_input_bytes') and io.get('triangle_input_bytes'):
        assert h['piece_bytes']==available<=top
    return dict(initial=before,remaining=after,diagonal=minimum,packed=top,merged=merged,
                wave=cache.get('bytes',0),pad=pad,entries=d['dof'],tolerance=h['tolerance'],
                written=io['written_bytes'],front=h['piece_bytes'],combinations=early['completed'])


def table(rows,cap):
    lines = ['# What fits before merging the strips','',
        'Use actual byte counters from [the 4 GHz correction trials](DEFECT.md) and '
        '[the initial 10 GHz impedance sweep](LARGE_SKIN.md). Both use the 100 inch '
        'rocket with 100 + 15j Ω surface impedance. The current count and ranks are '
        'specific to each run. These are file layout calculations, with no new solve '
        'or timing. All GB are decimal.','',
        'Subtract wave writes and writes of displaced factors and deferred corners '
        'from total temporary writes. Reverse the changes to byte counts due to '
        'packing off-diagonal arrays and storing one diagonal triangle. The remainder '
        'is all raw assembly writes, including every complete or partial replacement. '
        'Subtract the total outputs of replacements to recover the initial logical '
        'size. Subtract their inputs instead to get the final size after merging. '
        'Peak file space can be larger than the final size.','',
        '| Case | Currents | Tolerance | Merges | Written GB | Raw initial GB | Raw final GB | Diagonal min GB | Matrix file peak GB |',
        '|:---|---:|---:|---:|---:|---:|---:|---:|---:|']
    for label,v in rows:
        lines.append(f"| {label} | {v['entries']:,} | {v['tolerance']:g} | {v['combinations']} | "
            f"{v['written']/1.e9:.4f} | {v['initial']/1.e9:.4f} | {v['remaining']/1.e9:.4f} | "
            f"{v['diagonal']/1.e9:.4f} | {v['front']/1.e9:.4f} |")
    lines += ['','## Recode the same arrays','',
        'For fixed sector lengths and number of leaves, equally sized diagonal leaves '
        'up to integer rounding minimize the sum of squared leaf sizes. For n unknowns '
        'per sector store that diagonal at half its full byte count plus 4n bytes. '
        'Charge the rest at 100/128 of the ordinary single-precision byte count '
        'and add one 100-byte allowance per potential array. There are at most two '
        'arrays per original off-diagonal strip in the upper triangle. Using a lower '
        'bound on diagonal size here gives an upper bound on encoded size. Assume '
        'the non-diagonal arrays are contiguous as in the tested path.','',
        f'Use a file cap of {cap:g} GB. Charge the same wave storage as on the actual run. '
        'Positive spare means room for additional data. The last column gives the '
        'percentage increase in off-diagonal size, relative to the modeled upper '
        'estimate, that exhausts the cap without the disposable waves.','',
        '| Case | Before merges GB | After merges GB | Waves GB | Spare before GB | Spare before with waves GB | Growth to cap |',
        '|:---|---:|---:|---:|---:|---:|---:|']
    for label,v in rows:
        spare = cap*1.e9-v['packed']
        allowance = spare/(v['initial']-v['diagonal'])*128.
        lines.append(f"| {label} | {v['packed']/1.e9:.4f} | {v['merged']/1.e9:.4f} | "
                     f"{v['wave']/1.e9:.4f} | {spare/1.e9:.4f} | {(spare-v['wave'])/1.e9:.4f} | {allowance:.2f}% |")
    return lines


def write(files,cap):
    examples = [('Corrected 4',next(r for r in read(ROOT/'defect_full.jsonl')
                          if r['save']=='scratch/correct-packed-rocket-4.npy')),
                ('Loaded 10',read(ROOT/'loaded10.jsonl')[0])]
    records = [(s,raw(r)) for s,r in examples]
    for path in files:
        subset = [r for r in read(path) if r['case']=='production' and r['trial']['no_merge']]
        if not subset:
            raise ValueError('Expected at least one deferred trial')
        for r in subset:
            u = raw(r)
            assert u['initial']==records[0][1]['initial'] and not u['combinations']
        records.append(('Deferred 4',u))
    lines = table(records,cap)
    if files:
        lines += ['',f"The deferred 4 GHz measurement used {records[-1][1]['front']/1.e9:.4f} GB "
                  f"for the matrix. The predicted upper size from the preceding run was "
                  f"{records[0][1]['packed']/1.e9:.4f} GB."]
    lines += ['','**Scope of the estimate.** The bound holds only for the same input array sizes. '
              'New mesh priority, interpolation acceptance, rank tolerance, memory-driven '
              'fallbacks and early merging can change those sizes. Space for paging '
              'completed factors depends on the live operator and remaining RAM. '
              'A predicted fit for assembly cannot guarantee a completed sweep. '
              'The solver keeps the ordinary forecast and runtime guards.','',
              '## Reproduce','',
              'Use the linked measured records. Run this command in tools/FULL_WAVE.','',
              f"~~~bash\npython -m checks.footprint_report --cap {cap:g}"+(' '+' '.join(files) if files else ''),
              '~~~','']
    (ROOT/'FOOTPRINT.md').write_text('\n'.join(lines),encoding='utf8')


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('--cap',type=float,default=27.7)
    p.add_argument('files',nargs='*')
    write(**vars(p.parse_args()))
