import copy
import unittest

from shapes import CASES, FAMILIES, FREQ
from score import compare, summary


def example():
    timed, audits = [], []
    for key in CASES:
        common = dict(case=key, n=500, GHz=FREQ[key], scene='1'*64, passed=True, cond=1., backend='cpu',
                      digest='3'*64, peak=200., stages={'operators':2.,'factorization':1.})
        batch = [dict(shape=[500,n], b='2'*64, x='4'*64) for n in [256,105]*2]
        group = {}
        for arm in ('base', 'trial', 'ref'):
            group[arm] = dict(common, arm=arm, meshes=['5'*64]*2, calls={'p1_fixed': 1},
                              accuracy=dict(field=[0.,0.], misses=0, db=0., phase=0., low=0, null=0.),
                              batches=copy.deepcopy(batch))
        for step in group['ref']['batches']:
            step.update(base=[1e-15, 1e-15, 0, 0], trial=[1e-15, 1e-15, 0, 0])
        audits.append(group)
    for r in range(3):
        for i in range(len(CASES)):
            k = (i + 5*r) % len(CASES)
            for arm in (('base','trial') if (r+k)%2 == 0 else ('trial','base')):
                timed.append(dict(audits[k][arm], repeat=r, wall=10. if arm=='base' else 9.))
    return timed, audits


class PanelTests(unittest.TestCase):
    def setUp(self):
        self.t, self.a = example()

    def reject(self):
        with self.assertRaises(ValueError):
            compare(self.t, self.a)

    def test_valid(self):
        s = summary(compare(self.t, self.a))
        self.assertAlmostEqual(s['median_wall_pct'], -10.)
        self.assertEqual((s['family_wins'], s['pair_wins']), (len(FAMILIES), 48))

    def test_one_fixture_cannot_win(self):
        for row in self.t:
            if row['arm']=='trial':
                row['wall'] = 1 if row['case']=='foil' else 11
        s = summary(compare(self.t, self.a))
        self.assertAlmostEqual(s['median_wall_pct'], 10.)
        self.assertAlmostEqual(s['no_foil_pct'], 10.)
        self.assertEqual(s['case_wins'], 1)

    def test_case_median_resists_outlier(self):
        self.t[0]['wall'] = 1000
        self.assertAlmostEqual(compare(self.t, self.a)[0]['wall_pct'], -10.)

    def test_missing(self):
        self.t.pop()
        self.reject()

    def test_duplicate(self):
        self.t[3] = self.t[1]
        self.reject()

    def test_order(self):
        self.t.reverse()
        self.reject()

    def test_nonfinite(self):
        self.t[0]['wall'] = float('nan')
        self.reject()

    def test_repeated_planning_visits(self):
        self.a[0]['trial']['meshes'] *= 2
        compare(self.t, self.a)
        self.a[0]['trial']['meshes'][2] = 'a'*64
        self.reject()

    def test_mesh(self):
        self.a[0]['trial']['meshes'] = ['6'*64]*2
        self.reject()

    def test_reference(self):
        self.a[0]['ref']['batches'][-1]['b'] = '7'*64
        self.reject()

    def test_gate(self):
        self.t[3]['passed'] = False
        self.reject()

    def test_digest(self):
        self.t[3]['digest'] = '9'*64
        self.reject()

    def test_backend(self):
        self.t[3]['backend'] = 'cpu_hmatrix'
        self.reject()

    def test_silent_fallback(self):
        self.a[-1]['trial']['calls'] = {}
        self.reject()

    def test_residual(self):
        self.a[-1]['ref']['batches'][3]['trial'][1] = 1.000001e-12
        self.reject()

    def test_field(self):
        self.a[3]['trial']['accuracy']['field'][0] = 2e-10
        self.reject()

    def test_second_channel(self):
        self.a[-1]['base']['batches'].pop()
        self.reject()


if __name__ == '__main__':
    unittest.main()
