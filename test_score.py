"""Fail closed on simulated bad or missing measurements."""
from copy import deepcopy
import unittest
from score import read,result,plan,final_audits

class TestChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows=read('all.gz')+read('extra.gz')
        cls.audits=final_audits()
    def test_positive(self):
        _,s=result(self.rows,self.audits)
        self.assertEqual(s['delivered'],len(self.rows)*2888)
    def test_fails_closed(self):
        def seterr(a):
            next(iter(a[0]['points'][0]['checks'].values()))[0]['scaled']=2e-12
        for name,change in [
                ('gap',lambda r,a:r.pop()),('copy',lambda r,a:r.append(r[0])),
                ('stale mesh source',lambda r,a:r[0].update(scene='changed')),
                ('bad coverage',lambda r,a:r[-1]['points'].pop()),
                ('condition',lambda r,a:r[0]['points'][0].update(cond=1.1e6)),
                ('quality',lambda r,a:r[0]['points'][0].update(gate=False)),
                ('bad reference',lambda r,a:a[0]['plans'][0]['diff'][0].update(field=[2e-9,0.])),
                ('digest',lambda r,a:r[0].update(digest='corrupt')),
                ('missing audit',lambda r,a:a.pop()),
                ('budget',lambda r,a:r[1].update(reserved=6.)),
                ('residual',lambda r,a:seterr(a))]:
            r,a=deepcopy(self.rows),deepcopy(self.audits)
            with self.subTest(name=name):
                change(r,a)
                with self.assertRaises(ValueError):result(r,a)
    def test_parent_grant(self):
        for r in self.rows:
            for w in r['workers']:
                if w.get('deferred'):
                    i=next(i for i,t in enumerate(r['points']) if t['f']==w['f'])
                    self.assertEqual(plan(r)[i],4)
if __name__=='__main__':unittest.main()
