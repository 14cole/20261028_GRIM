"""Damage the FMM operator on purpose and see whether its self-check notices.

    python studies/fmm_backend/faults.py kite 1 --seeds 0 1 2 3 --results new.jsonl
    python studies/fmm_backend/faults.py kite 1 --oracle --results new.jsonl
    python studies/fmm_backend/faults.py kite 1 --rules --results new.jsonl
    python studies/fmm_backend/faults.py --table new.jsonl

Each fault is one whole solve per check: ``old`` is the study's first check (48
fixed rows), ``new`` is integrity.py. A solve that returns fields is compared
with Dense on the same mesh. ``built`` faults happen before a block gets its
checksum, as a construction error would. ``later`` faults happen after assembly,
``solving`` ones between two batches of angles. ``--oracle`` makes GHOST's own
coefficient code return one wrong value once, for the FMM and for Compressed.
``--rules`` damages what the study's own quadrature computes with, the same way in
both of its evaluations.

``stopped`` ended the solve. ``replaced`` means that the operator was refused and
GHOST's Compressed solved the system in its place. ``delivered`` was not noticed.
"""
import argparse
import json
from pathlib import Path
import sys
import threading
import warnings
from unittest.mock import patch

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pipeline
import backend
import integrity
import quadrature
from ghost_backend.compressed.coefficients import PairedNativeOracle
from ghost_backend.compressed.regional_coefficients import PairedOracle
from toeplitz import Row, Toeplitz

# kind of block, what happens to it
BUILT = [('near', 'coefficient'), ('near', 'row'), ('near', 'columns swapped'), ('source map', 'coefficient'), ('source map', 'column'),
         ('test map', 'coefficient'), ('test map', 'column'), ('translation', 'coefficient'), ('translation', 'whole'), ('index', 'shifted')]
LATER = [('near', 'coefficient'), ('source map', 'coefficient'), ('test map', 'coefficient'), ('translation', 'coefficient'),
         ('index', 'shifted'), ('compiled copy', 'coefficient'), ('compiled steps', 'shifted')]
SIZES = 1e-9, 1e-6, 1e-3, 1.
HARM = 1e-10                # field error over the peak, the project's former acceptance limit


def damage(block, how, size, rng):
    """Change a stored block in place; False if this block cannot carry the fault."""
    if isinstance(block, Row):
        return damage(block.parts[rng.integers(len(block.parts))], how, size, rng)
    if isinstance(block, Toeplitz):
        # The middle of a generator carries most of the interaction.
        g, middle = block.g, len(block.g)//2
        g[slice(None) if how == 'whole' else middle+int(rng.integers(-2, 3))] *= 1+size
        return True
    if how == 'shifted':
        if len(block) < 2:
            return False
        block[...] = np.roll(block, 1)
        return True
    # Unknowns that do not radiate into a medium have empty columns; damage there changes nothing.
    rows, columns = np.flatnonzero(abs(block).max(1)), np.flatnonzero(abs(block).max(0))
    if not len(rows):
        return False
    if how == 'columns swapped':
        j = int(rng.integers(block.shape[1]-1))
        block[:, [j, j+1]] = block[:, [j+1, j]]
    elif how == 'coefficient':        # the largest of a random row or column
        if rng.integers(2):
            i = int(rng.choice(rows)); block[i, abs(block[i]).argmax()] *= 1+size
        else:
            j = int(rng.choice(columns)); block[abs(block[:, j]).argmax(), j] *= 1+size
    elif how == 'row':
        block[int(rng.choice(rows))] *= 1+size
    elif how == 'column':
        block[:, int(rng.choice(columns))] *= 1+size
    else:
        block *= 1+size
    return True


def every(operator, kind):
    """Every array of one kind that holds coefficients: near blocks, all maps, all translations."""
    tables = {'near': [b for _, _, b in operator.near], 'source map': [t[3] for t in operator.up],
              'test map': [t[3] for t in operator.down], 'translation': [t[3] for t in operator.m2l]}
    parts = [p for b in tables[kind] for p in (b.parts if isinstance(b, Row) else [b])]
    return [p.g if isinstance(p, Toeplitz) else p for p in parts]


def stored(operator, kind):
    """The blocks that a fault of this kind may hit."""
    leaf = lambda table: [t[3] for t in table if t[2][2]]
    return {'near': lambda: [b for _, _, b in operator.near], 'source map': lambda: leaf(operator.up),
            'test map': lambda: leaf(operator.down), 'translation': lambda: [t[3] for t in operator.m2l],
            'index': lambda: [t[2] for t in operator.m2l]}[kind]()


class Fault:
    """Applies one fault, once, at its stage."""
    def __init__(self, stage, kind, how, size, seed):
        self.stage, self.kind, self.how, self.size = stage, kind, how, size
        self.rng, self.done, self.batches = np.random.default_rng([seed, 80]), False, 0

    def strike(self, operator):
        if self.done:
            return
        if self.kind.startswith('compiled'):
            programs = list(operator.programs.values())
            if not programs:
                return
            program = programs[self.rng.integers(len(programs))]
            if self.kind == 'compiled steps':
                useful = np.flatnonzero((program.ops['source'] == 0) & (program.ops['source_row'] > 0))
                program.ops['source_row'][useful[self.rng.integers(len(useful))]] -= 1
                self.done = True
                return
            own = [a for a in program.copies if a.dtype == complex and a.ndim == 1 and len(a) > 8]
            if own:
                g = own[self.rng.integers(len(own))]
                g[len(g)//2] *= 1+self.size
                self.done = True
            return
        blocks = stored(operator, self.kind)
        for i in self.rng.permutation(len(blocks)):
            if damage(blocks[i], self.how, self.size, self.rng):
                self.done = True
                return

    def hooks(self):
        """Patches that call ``strike`` at the right moment."""
        fault, seal, begin, solve = self, backend.Seal.__init__, backend.FMMFactor.__init__, backend.FMMFactor.solve

        def sealing(this, operator, stamps=None):
            if fault.stage == 'built' and not fault.done:
                fault.strike(operator)
                stamps = None              # so the checksum is taken of the damaged block
            seal(this, operator, stamps)

        def factoring(this, operator, *a, **k):
            begin(this, operator, *a, **k)
            if fault.stage == 'later':
                fault.strike(operator)

        def solving(this, rhs):
            inner = this.checkpoint

            def checkpoint():
                fault.batches += 1
                if fault.stage == 'solving' and fault.batches == 2:
                    fault.strike(this.a)
                return inner()
            this.checkpoint = checkpoint
            try:
                return solve(this, rhs)
            finally:
                this.checkpoint = inner
        return [patch.object(backend.Seal, '__init__', sealing), patch.object(backend.FMMFactor, '__init__', factoring),
                patch.object(backend.FMMFactor, 'solve', solving)]


class OracleFault:
    """One near coefficient that GHOST's coefficient code returns wrong, once."""
    def __init__(self, size, seed):
        self.size, self.rng, self.done = size, np.random.default_rng([seed, 5]), False
        self.calls = int(self.rng.integers(8))          # near blocks to let pass first
        self.lock = threading.Lock()                    # threads assemble the near field

    def hooks(self):
        def wrap(cls):
            inner = cls.get_with_error

            def get(oracle, rows, columns, *a):
                value = inner(oracle, rows, columns, *a)
                shared = np.intersect1d(rows, columns)
                with self.lock:
                    if self.done or not isinstance(value, list) or len(shared) < 16:
                        return value
                    self.calls -= 1
                    if self.calls < 0:
                        block = value[0][0].copy()
                        row = int(np.flatnonzero(np.asarray(rows) == self.rng.choice(shared))[0])
                        block[row, abs(block[row]).argmax()] *= 1+self.size
                        value[0], self.done = (block, *value[0][1:]), True
                return value
            return patch.object(cls, 'get_with_error', get)
        return [wrap(PairedOracle), wrap(PairedNativeOracle)]


RULES = ('Gauss weight', 'logarithmic weight', 'kernel table', 'kernel series', 'too few points')


class RuleFault:
    """A wrong constant in ``quadrature.py`` that every coefficient sees, in both evaluations."""
    def __init__(self, kind, size, seed):
        self.kind, self.size, self.done = kind, size, False
        self.rng = np.random.default_rng([seed, 11])
        self.draw = self.rng.random(3)

    def hooks(self):
        rules, medium, rows = quadrature._rules(), quadrature._medium, quadrature.Quadrature.near_rows

        def damaged_rules():
            found = [a.copy() for a in rules]
            order = 3+int(self.draw[0]*10)                  # the orders that most pairs use
            weights = found[1 if self.kind == 'Gauss weight' else 3][order]
            weights[int(self.draw[1]*order)] *= 1+self.size
            self.done = True
            return found

        def damaged_medium(*a, **k):
            record, table = medium(*a, **k)
            if self.kind == 'kernel series':
                record['abcd'[int(self.draw[0]*4)]][int(self.draw[1]*3)] *= 1+self.size
            else:                                           # one interval, near where the table begins
                first = int(np.flatnonzero(abs(table).max((1, 2)))[0])
                table[first+int(self.draw[0]*min(20, len(table)-first))] *= 1+self.size
            self.done = True
            return record, table

        def coarse(this, pool, stamp=lambda block: block, tolerance=1e-14, leaves=None):
            self.done = True
            return rows(this, pool, stamp, max(tolerance, self.size), leaves)
        if self.kind.endswith('weight'):
            return [patch.object(quadrature, '_rules', damaged_rules)]
        if self.kind.startswith('kernel'):
            return [patch.object(quadrature, '_medium', damaged_medium)]
        return [patch.object(quadrature.Quadrature, 'near_rows', coarse)]


def first_check(operators, oracle, seed=None):
    """What the study did before integrity.py: 48 rows, always the same ones."""
    for f in operators:
        rows = np.sort(np.random.default_rng(7).choice(f.n, min(48, f.n), replace=False))
        f.sample, f.exact = rows, np.concatenate([f.system.oracle.get(rows, np.arange(s, min(f.n, s+8192)))
                                                  for s in range(0, f.n, 8192)], axis=1)
        f.comparison = dict(seconds=0.)


def trial(case, fault, check, reference, profile, threads, seed=0, method='fmm'):
    patches = fault.hooks() if fault else []
    if check == 'old':
        patches += [patch.object(backend, 'compare', first_check), patch.object(integrity.Seal, 'verify', lambda self, stage: None)]
    for p in patches:
        p.start()
    try:
        with warnings.catch_warnings():
            warnings.simplefilter('ignore')
            report, fields = pipeline.run(*case, method, 361, threads=threads, settings=dict(profile=profile, seed=seed))
    except Exception as error:          # a damaged index may also crash the solve, which is as good
        return dict(outcome='stopped', by=type(error).__name__, message=str(error)[:160])
    finally:
        for p in reversed(patches):
            p.stop()
    error = float((abs(fields-reference).max(0)/abs(reference).max(0)).max())
    result = dict(outcome='delivered', gate=bool(report['gate']), field_error=error, unknowns=report['unknowns'])
    replaced = report.get('handed_over')
    if replaced:
        result.update(outcome='replaced', by=replaced[0]['reason'].split(':')[0], message=replaced[0]['reason'][:160])
    if method == 'fmm':
        result['near_error'] = max((e for e in report['near_error'] if e is not None), default=None)
    return result


def study(name, frequency, seeds, profile, threads, out, checks=('old', 'new')):
    case = name, frequency
    _, reference = pipeline.run(*case, 'dense', 361, threads=threads, compression='off')
    jobs = [('built', *b, s) for b in BUILT for s in (SIZES if b[1] not in ('columns swapped', 'shifted') else (1.,))]
    jobs += [('later', *b, s) for b in LATER for s in ((1e-9, 1e-3) if b[1] != 'shifted' else (1.,))]
    jobs += [('solving', kind, 'coefficient', 1e-3) for kind in ('near', 'test map', 'translation')]
    for check in checks:
        out(dict(geometry=name, frequency=frequency, stage='none', check=check, **trial(case, None, check, reference, profile, threads)))
    for stage, kind, how, size in jobs:
        for seed in seeds:
            for check in checks:
                fault = Fault(stage, kind, how, size, seed)
                result = trial(case, fault, check, reference, profile, threads, seed)
                out(dict(geometry=name, frequency=frequency, stage=stage, kind=kind, how=how, size=size, seed=seed,
                         check=check, applied=fault.done, **result))


def oracle_study(name, frequency, seeds, profile, threads, out):
    case = name, frequency
    _, reference = pipeline.run(*case, 'dense', 361, threads=threads, compression='off')
    for method in ('compressed', 'fmm'):
        for size in SIZES[1:]:
            for seed in seeds:
                fault = OracleFault(size, seed)
                result = trial(case, fault, 'new', reference, profile, threads, seed, method)
                out(dict(geometry=name, frequency=frequency, stage='oracle', kind=method, how='coefficient', size=size,
                         seed=seed, check='new', applied=fault.done, **result))


def rule_study(name, frequency, seeds, profile, threads, out):
    case = name, frequency
    _, reference = pipeline.run(*case, 'dense', 361, threads=threads, compression='off')
    for kind in RULES:
        for size in SIZES:
            for seed in seeds if kind != 'too few points' else seeds[:1]:
                fault = RuleFault(kind, size, seed)
                result = trial(case, fault, 'new', reference, profile, threads, seed)
                out(dict(geometry=name, frequency=frequency, stage='rules', kind=kind, how='constant', size=size,
                         seed=seed, check='new', applied=fault.done, **result))


def table(records):
    """How many faults were caught, and what happened to the fields when one was not."""
    groups = {}
    for r in records:
        if r.get('applied', True):
            groups.setdefault((r['stage'], r.get('kind', ''), r.get('how', '')), {}).setdefault(r['check'], []).append(r)
    print('| Fault | Old check: caught | missed, field error over {0:g} (worst) | New check: caught | missed, field error over {0:g} (worst) '
          '| new: largest harmless miss |\n|---|---|---|---|---|---|'.format(HARM))
    for (stage, kind, how), checks in groups.items():
        cells = []
        for check in ('old', 'new'):
            found = checks.get(check, [])
            missed = [r['field_error'] for r in found if r['outcome'] == 'delivered']
            harmful = [e for e in missed if not e <= HARM]
            cells += ['{} of {}'.format(len(found)-len(missed), len(found)),
                      '{} ({:.0e})'.format(len(harmful), max(harmful)) if harmful else '0']
        mild = [e for e in missed if e <= HARM]
        print('| {}{} | {} | {} |'.format(stage, ': {}, {}'.format(kind, how) if kind else '', ' | '.join(cells),
                                          '{:.0e}'.format(max(mild)) if mild else ''))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('geometry', nargs='?'); p.add_argument('frequency', nargs='?', type=float)
    p.add_argument('--seeds', type=int, nargs='+', default=[0, 1, 2, 3]); p.add_argument('--profile', default='compact')
    p.add_argument('--threads', type=int, default=4); p.add_argument('--results', type=Path)
    p.add_argument('--table', type=Path); p.add_argument('--oracle', action='store_true')
    p.add_argument('--rules', action='store_true')
    p.add_argument('--checks', nargs='+', choices=('old', 'new'), default=['old', 'new'])
    a = p.parse_args()
    if a.table:
        table([json.loads(l) for l in a.table.read_text().splitlines()])
        return
    records = []

    def out(record):
        records.append(record)
        if a.results:
            with a.results.open('a') as f:
                f.write(json.dumps(record)+'\n')
    if a.oracle or a.rules:
        (oracle_study if a.oracle else rule_study)(a.geometry, a.frequency, a.seeds, a.profile, a.threads, out)
    else:
        study(a.geometry, a.frequency, a.seeds, a.profile, a.threads, out, a.checks)
    table(records)


if __name__ == '__main__':
    main()
