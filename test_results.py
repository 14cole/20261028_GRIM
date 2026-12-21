"""Negative controls for the offline scorer, with all writes disabled."""
import unittest
from unittest.mock import patch
import results as r

class Checks(unittest.TestCase):
    def rejected(self,name,edit,check):
        original=r.read
        def change(p):
            data=list(original(p))
            if str(p)==name:edit(data)
            return iter(data)
        with patch.object(r,'read',change),patch.object(r,'write'),self.assertRaises(ValueError):
            check()

    def test_missing_pair(self):
        self.rejected('fixed0.gz',lambda d:d.pop(),r.timing)

    def test_wrong_binary(self):
        self.rejected('fixed1.gz',lambda d:d[0].update(sha='0'*64),r.timing)

    def test_wrong_fields(self):
        self.rejected('fixed2.gz',lambda d:d[0].update(fields='1'*64),r.timing)

    def test_stale_digest(self):
        self.rejected('fixed3.gz',lambda d:d[0].update(digest='f'*64),r.timing)

    def test_inconsistent_reference(self):
        self.rejected('extra-contrast.gz',lambda d:d[-1]['sample']['batches'][0].update(x='changed'),lambda:r.fits(True))

    def test_missing_fit(self):
        self.rejected('fits-backed.gz',lambda d:d.pop(0),lambda:r.fits(True))

    def test_false_clear(self):
        self.rejected('fits-insert.gz',lambda d:d[-1]['sample']['batches'][0]['standard0'].update(e_over=0),lambda:r.fits(True))

    def test_nonfinite(self):
        with self.assertRaises(ValueError):
            r.finite({'b':[float('nan')]})

if __name__=='__main__':
    unittest.main()
