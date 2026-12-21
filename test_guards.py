"""Offline, synthetic guards. No GitHub calls or solver runs."""
from copy import deepcopy
import importlib.util
import json
from pathlib import Path
import sys
import unittest


def local(name):
    spec = importlib.util.spec_from_file_location(name, Path(__file__).with_name(name+'.py'))
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


pilot = local('pilot')
board_path = Path(sys.argv.pop(1))/'orchestration/tools/board.py'
pilot.check(pilot.sha(board_path.read_bytes().replace(b'\r\n',b'\n')) ==
            pilot.TOOLS['board.py'], 'wrong board helper')
spec = importlib.util.spec_from_file_location('board', board_path)
board = importlib.util.module_from_spec(spec)
spec.loader.exec_module(board)


class GuardTest(unittest.TestCase):
    def setUp(self):
        self.when = '2026-12-21T19:00:00Z'
        self.t = dict(owner='windows',revision=1,baseline=pilot.PR,candidate=pilot.FIX,
                      dependencies=['G2D-0047'])
        self.ledger = {'G2D-0048':dict(task=self.t,token='one',at=self.when,state='running'),
                       'G2D-0047':dict(task=dict(owner='cloud',candidate=pilot.FIX),state='completed'),
                       'G2D-0006':dict(task=dict(owner='windows'),state='blocked')}
        self.result = json.loads(Path(__file__).with_name('rehearsal.json').read_bytes())['record']
        self.result['cpus'] = [16,8]
        for u in self.result['units']:
            u['grant']['cpus'] = 4

    def test_nominal(self):
        pilot.authorize(board,self.ledger,'one',self.when)
        pilot.validate(self.result,pilot.WIN,True)

    def test_held(self):
        for key,state in [('G2D-0047','approved'),('G2D-0048','queued'),('G2D-0006','running')]:
            x = deepcopy(self.ledger)
            x[key]['state'] = state
            with self.subTest(key=key), self.assertRaises(RuntimeError):
                pilot.authorize(board,x,'one',self.when)

    def test_drift(self):
        for k in ('baseline','candidate','owner','revision','dependencies'):
            x = deepcopy(self.ledger)
            x['G2D-0048']['task'][k] = 'different'
            with self.subTest(k=k), self.assertRaises(RuntimeError):
                pilot.authorize(board,x,'one',self.when)

    def test_stale(self):
        with self.assertRaises(RuntimeError):
            pilot.authorize(board,self.ledger,'one','2026-12-22T19:00:00Z')
        with self.assertRaises(RuntimeError):
            pilot.authorize(board,self.ledger,'old',self.when)

    def test_other_running(self):
        self.ledger['G2D-0000'] = dict(task=dict(owner='windows'),state='running')
        with self.assertRaises(RuntimeError):
            pilot.authorize(board,self.ledger,'one',self.when)

    def test_reject(self):
        for key,v in [('mode','serial'),('memory_budget_gib',4),('maximum_active_workers',1),
                      ('peak_reserved_gib',3.3),('units_lost_to_worker_failure',1),
                      ('units_deferred_for_memory',1),('units_deferred_for_scratch',1),
                      ('workers',4)]:
            x = deepcopy(self.result)
            x['plan'][key] = v
            with self.subTest(key=key), self.assertRaises(RuntimeError):
                pilot.validate(x,pilot.WIN,True)
        for key,v in [('retries',1),('n',99),('grant',{'cpus':2}),('mesh','wrong'),('backend','gpu')]:
            x = deepcopy(self.result)
            x['units'][0][key] = v
            with self.subTest(key=key), self.assertRaises(RuntimeError):
                pilot.validate(x,pilot.WIN,True)
        with self.assertRaises(RuntimeError):
            pilot.validate(self.result,pilot.LINUX,True)


if __name__ == '__main__':
    unittest.main()
