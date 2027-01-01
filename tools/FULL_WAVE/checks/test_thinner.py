"""Check all coefficient selections against exact orthonormal or full products."""
from functools import partial
import unittest
from unittest.mock import patch

import numpy as np

from fullwave.direct import Stats
from fullwave import correction
from .test_defect import data, problem
from .thinner import METHODS, shorter, prepare


class Selection(unittest.TestCase):
    def test_bound(self):
        rng = np.random.default_rng(702)
        n = 80
        q = np.linalg.qr(data(rng,(160,n)))[0].astype('F')
        # Decaying spectrum with deliberately out-of-order singular directions.
        v = (data(rng,(n,864))*10.**np.linspace(-5.,1.,n)[:,None]).astype('F')
        a = q@v
        for name in METHODS:
            with self.subTest(name=name):
                x,y,k = shorter(q,v,.02,name)
                self.assertLessEqual(len(y),k)
                self.assertLessEqual(np.linalg.norm(a-x@y),.010001*np.linalg.norm(a))
                if name in ('full','order'):
                    self.assertLess(len(y),k)
                with self.assertRaises(InterruptedError):
                    shorter(q,v,.02,name,lambda:True)

    def test_factor(self):
        for method in METHODS[1:]:
            with self.subTest(method=method), problem(True,True,True) as (h,a,rng):
                b = data(rng,(len(a),7))
                guard = h.cfg.budget
                h.cfg.factor_tolerance = .03
                s = Stats()
                guard.enter('factorization',guard.limit)
                with patch.object(correction,'borrow',partial(prepare,method=method)):
                    f = h.factor(s,None)
                guard.enter('substitution',guard.limit)
                x = h.solve(b,s,None,f)
                self.assertLess(np.linalg.norm(a@x[h.order]-b[h.order]),4.e-6*np.linalg.norm(b))
                guard.finish_factor(f)
                self.assertEqual(guard.bytes,0)
                self.assertEqual(h.cfg.spool.report()['live_bytes'],0)
