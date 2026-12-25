"""Run GHOST's own tests with the FMM in place of Compressed.

    python studies/fmm_backend/validate.py --results new.jsonl                    # every module but this study's
    python studies/fmm_backend/validate.py test_twod_geometries test_twod_mirror
    python studies/fmm_backend/validate.py --audit bridge60 --results new.jsonl   # GHOST's comparison with dense LU

Each test is one line: its outcome, how many systems the FMM solved in it, and how many it handed
to Compressed. The FMM goes by Compressed's name here, with zeros for the statistics that GHOST's
comparison with dense LU prints. Tests that look inside Compressed's own data structures cannot pass
with another operator; what counts is whether a test of fields, limits or safeguards fails.

Most tests leave the backend to GHOST, which takes Dense for bodies as small as theirs. ``--every``
makes Compressed's hierarchical operator, and so the FMM, the default at any size. ``--plain`` leaves
the FMM out, which shows what fails with ``--every`` anyway.
"""
import argparse
from contextlib import nullcontext, redirect_stdout
import io
import json
import os
from pathlib import Path
import runpy
import sys
import time
import unittest
from unittest.mock import patch
import warnings

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(Path(__file__).resolve().parent)]
import backend
from ghost_backend.twod import solver


class Outcomes(unittest.TestResult):
    """One record per test, with what the FMM did in it."""
    def __init__(self, events, out):
        super().__init__()
        self.events, self.out = events, out

    def counts(self):
        return len(self.events), len(getattr(self.events, 'handed_over', ()))

    def startTest(self, test):
        super().startTest(test)
        self.before, self.started, self.outcome, self.message = self.counts(), time.perf_counter(), 'passed', ''

    def note(self, outcome, detail=''):
        self.outcome = outcome
        self.message = self.message or str(detail)[:300]

    def addError(self, test, err):
        super().addError(test, err)
        if hasattr(self, 'outcome') and test is not None and hasattr(test, '_testMethodName'):
            self.note('error', '{}: {}'.format(err[0].__name__, err[1]))
        else:
            self.out(dict(test=str(test), outcome='error', message=str(err[1])[:300], solved=0, handed_over=0, seconds=0.))

    def addFailure(self, test, err):
        super().addFailure(test, err)
        self.note('failed', err[1])

    def addSkip(self, test, reason):
        super().addSkip(test, reason)
        self.note('skipped', reason)

    def addSubTest(self, test, subtest, err):
        super().addSubTest(test, subtest, err)
        if err is not None:
            self.note('failed', '{}: {}'.format(err[0].__name__, err[1]))

    def stopTest(self, test):
        super().stopTest(test)
        solved, handed = (b-a for a, b in zip(self.before, self.counts()))
        self.out(dict(test=test.id().removeprefix('tests.'), outcome=self.outcome, message=self.message,
                      solved=solved, handed_over=handed, seconds=time.perf_counter()-self.started))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('modules', nargs='*'); p.add_argument('--results', type=Path)
    p.add_argument('--audit', metavar='CASE'); p.add_argument('--degree', type=int, default=1)
    p.add_argument('--plain', action='store_true'); p.add_argument('--every', action='store_true')
    a = p.parse_args()

    if a.every:
        os.environ.update(GHOST_CPU_FACTORIZATION='compressed', GHOST_HMATRIX_MIN_UNKNOWNS='1')

    def out(record):
        record.update(fmm=not a.plain, every=a.every)
        print(json.dumps(record), flush=True)
        if a.results:
            with a.results.open('a') as f:
                f.write(json.dumps(record)+'\n')
    statistics = dict(compressed=dict.fromkeys(('eta', 'extended_cluster_limit', 'max_rank', 'geometry_queries',
                                                'geometry_coefficients', 'coefficient_fraction', 'shared_query_targets',
                                                'interaction_lists', 'dense_interaction_lists', 'retained_bytes'), 0),
                      preconditioners=[dict(max_rank=0, bytes=0)], max_sampled_backward_error=0.)
    record_backend = solver._record_dense_backend_event

    def as_compressed(**event):
        """Several tests ask for Compressed by its name, or its statistics, before they look at the fields."""
        if event.get('used') == 'cpu_fmm':
            statistics['compressed']['experiment'] = os.environ.get('GHOST_HMATRIX_EXPERIMENT', 'standard')
            event.update(used='cpu_hmatrix', compressed=statistics)
        record_backend(**event)
    with nullcontext([]) if a.plain else backend.installed('direct') as events, warnings.catch_warnings(), \
            patch.object(solver, '_record_dense_backend_event', as_compressed):
        warnings.simplefilter('ignore')
        if a.audit:
            started, sys.argv = time.perf_counter(), ['benchmark', a.audit, 'audit', '--degree', str(a.degree)]
            printed = io.StringIO()
            try:
                with redirect_stdout(printed):
                    runpy.run_path(str(ROOT/'scripts/benchmark_twod_asymmetric.py'), run_name='__main__')
                outcome, message = 'passed', ''
            except SystemExit as error:
                outcome, message = ('failed', str(error)) if error.code else ('passed', '')
            except Exception as error:
                outcome, message = 'error', '{}: {}'.format(type(error).__name__, error)[:300]
            report = json.loads(printed.getvalue() or '{}')
            out(dict(test='audit {} P{}'.format(a.audit, a.degree), field_error=report.get('relative_peak_error'),
                     unknowns=report.get('dofs'), outcome=outcome, message=message, solved=len(events),
                     handed_over=len(getattr(events, 'handed_over', ())), seconds=time.perf_counter()-started))
            return
        names = a.modules or sorted(f.stem for f in (ROOT/'tests').glob('test_*.py') if f.stem != 'test_twod_fmm_study')
        for name in names:
            unittest.defaultTestLoader.loadTestsFromName('tests.'+name).run(Outcomes(events, out))


if __name__ == '__main__':
    main()
