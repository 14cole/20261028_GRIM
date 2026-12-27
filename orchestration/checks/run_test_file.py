"""Run one unittest file and write each test's outcome: START_FOLDER FILE OUT.json

A test that takes longer than TEST_LIMIT seconds (default 600) ends the file, after telling where it stands:
a window that waits for an answer would hold it forever.
"""
import faulthandler
import json
import os
import sys
import time
import unittest

folder, name, out = sys.argv[1:4]
LIMIT = float(os.environ.get('TEST_LIMIT') or 600)


class Outcomes(unittest.TextTestResult):
    def __init__(self, *args, **named):
        super().__init__(*args, **named)
        self.seen, self.clock = {}, {}

    def startTest(self, test):
        super().startTest(test)
        faulthandler.dump_traceback_later(LIMIT, exit=True)
        self.clock[test.id()] = time.time()
        self.seen[test.id()] = {'state': 'ok'}

    def stopTest(self, test):
        faulthandler.cancel_dump_traceback_later()
        self.seen[test.id()]['seconds'] = round(time.time() - self.clock[test.id()], 2)
        super().stopTest(test)

    def _bad(self, test, state, err):
        self.seen.setdefault(test.id(), {}).update(state=state, detail=self._exc_info_to_string(err, test)[-2500:])

    def addFailure(self, test, err):
        super().addFailure(test, err); self._bad(test, 'failed', err)

    def addError(self, test, err):
        super().addError(test, err); self._bad(test, 'error', err)

    def addSubTest(self, test, subtest, err):
        super().addSubTest(test, subtest, err)
        if err is not None:
            self._bad(test, 'failed', err)

    def addSkip(self, test, reason):
        super().addSkip(test, reason); self.seen.setdefault(test.id(), {}).update(state='skipped', detail=reason)

    def addExpectedFailure(self, test, err):
        super().addExpectedFailure(test, err); self.seen[test.id()]['state'] = 'expected failure'

    def addUnexpectedSuccess(self, test):
        super().addUnexpectedSuccess(test); self.seen[test.id()]['state'] = 'unexpected success'


sys.path.insert(0, '.')
suite = unittest.defaultTestLoader.discover(folder, pattern=name)
result = unittest.TextTestRunner(resultclass=Outcomes, verbosity=1).run(suite)
json.dump(result.seen, open(out, 'w', encoding='utf-8'), indent=1)
sys.exit(0 if result.wasSuccessful() and result.testsRun else 1)
