"""Recreate the compact review tables from the raw, per-process JSON lines."""
from pathlib import Path
import json
from itertools import groupby


def rows(key):
    return [json.loads(row) for row in Path('results', key+'.jsonl').read_text().splitlines() if row.strip()]


def fmt(v):
    if isinstance(v, float):
        return f'{v:.4g}'
    if isinstance(v, list):
        return ', '.join(map(str, v))
    if v is None:
        return '—'
    return str(v)


def table(data, columns):
    if not data:
        return ''
    names = [label for _, label in columns]
    def line(values):
        return '| '+' | '.join(fmt(v) for v in values)+' |'
    out = [line(names), line(['---']*len(columns))]
    for row in data:
        out.append(line([row.get(key) for key, _ in columns]))
    return '\n'.join(out)+'\n'


def machine(r):
    return r['cpu'], r['threads'], r['system'], r['numpy'], r['scipy']


def measured(data, columns, error=None):
    output = []
    for (cpu, cores, system, numpy, scipy), records in groupby(data, key=machine):
        output.append(f'{cpu}, {cores} requested threads, {system}, NumPy {numpy}, SciPy {scipy}.')
        output.append(table(list(records), columns+[
            ('seconds', 's'), ('peak_MiB', 'peak MiB')]+(error or [
            ('pct_1dB', '% ≤1 dB'), ('over_3dB', '>3 dB'), ('worst_dB', 'max dB'),
            ('weak_worst_dB', 'weak max dB'), ('relative_complex_peak', 'max ΔF/peak')])))
    return '\n\n'.join(output)


def investigation():
    sections = ['# Preselection measurements',
                'Regenerate with `python -m checks.investigate` and `python -m checks.tables`. '
                'Reference runs use `checks.reference_run` as described in LOG.md. '
                'Each time is wall time for the indicated part. Memory is the peak resident set '
                'of that process including Python, reference arrays and imports. '
                'In multi-row processes, the peak carries forward. CPU quota was four cores on Linux. '
                'dB columns score magnitudes at or above −40 dB from the reference peak. '
                'Weak columns cover the remaining samples. Both magnitudes are clamped at −300 dB '
                'for ratios involving exact zeros. ΔF includes phase. All comparisons are per sample.']
    def section(title, desc, data, columns, error=None):
        sections.extend(['## '+title, desc, measured(data, columns, error)])
    case = [('case', 'method')]
    section('Independent reference', 'PEC sphere, 0.5 GHz. Compared with the exact field.',
            rows('reference'), [('level','subdivisions'), ('order','order'), ('dof','unknowns')])
    section('Modal equation stress', 'Exact spherical trace projectors and radial finite elements. '
            'The PEC test perturbs the dimensionless pivot by a fixed complex offset. '
            'The dielectric test adds seeded independent errors to each small matrix. '
            'These probe conditioning and do not measure triangle discretization error.',
            rows('equations'), case+[('share','share'), ('eps','ε'), ('cells','cells'),
                                    ('perturbation','perturbation'), ('minimum_pivot','min pivot'),
                                    ('max_condition','max κ')])
    section('Elements', 'PEC sphere at 0.5 GHz. Flat or radially mapped triangles, '
            'Duffy self treatment and tensor quadrature for distinct panels. Compared with Mie.',
            rows('elements'), [('level','level'), ('family','family'), ('curved','curved'),
                               ('order','order'), ('dof','unknowns')])
    section('Interface continuity', 'Broken half functions with an edge penalty, '
            'compared with exact connectivity on the same discretization. Timing covers the solve.',
            rows('penalty'), case+[('penalty','penalty'), ('unknowns','unknowns'),
                                   ('condition','κ'), ('relative_jump','jump')])
    section('Paired faces', 'Five integrations per row, separation in units of the triangle base. '
            'Compared with order 32 graded testing and analytic source moments.',
            rows('quadrature'), [('kind','rule'), ('height','gap'), ('order','order')],
            [('relative_frobenius','relative matrix error')])
    section('Volume cells', 'Homogeneous sphere. Dense dipole system compared with Mie.',
            rows('volume'), [('n','cells across'), ('samples','subsamples/axis'),
                             ('eps','ε'), ('dof','unknowns')])
    section('Algebra', 'Same reference EFIE, compared with full complex128 LU. '
            'Setup includes compression but excludes matrix generation. The factor fraction counts '
            'stored factor entries in double-complex equivalents, excluding workspace and the input. '
            'The number of incident columns includes both polarizations. See JSON for separate Mie errors.',
            rows('algebra'), case+[('tol','tol'), ('looks','samples'), ('columns','columns'),
                                   ('factor_fraction','factor fraction'), ('solve_s','solve s')])
    section('Mirrors', 'Same discretization as the unsplit solve. Timed projection and solves only.',
            rows('symmetry'), [('mirrors','planes'), ('sizes','sizes'), ('storage_fraction','matrix fraction')])
    section('Separated primitive', 'Helmholtz Green function on separated strips. '
            'The middle-level trial measures only one complementary partition, not a full butterfly. '
            'Direct and SVD trials start with the sampled matrix. Diagonal translation builds both maps. '
            'Wall time includes five applications to each block of right-hand sides.',
            rows('separation'), case+[('width','width/λ'), ('order','order'), ('ratio','storage ratio'),
                                      ('apply_s','s/application')], [('relative_error','relative error')])
    section('Coating and sweep shortcuts', 'Normal-incidence impedance versus a physical layer. '
            'Complex splines versus a direct frequency sweep. Neighboring LU as preconditioner versus '
            'new LU on the same triangles, excluding assembly.',
            rows('sweeps'), case+[('eps','ε'), ('kind','body'), ('stride','stride'),
                                 ('max_probe_rel','probe error'), ('relative_frequency','Δf/f'), ('steps','iterations')])
    Path('results/INVESTIGATION.md').write_text('\n\n'.join(sections).rstrip()+'\n', encoding='utf-8')


if __name__=='__main__':
    investigation()
