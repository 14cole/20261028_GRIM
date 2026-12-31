"""Reciprocal pairs and transpose-symmetric current factors."""
import unittest
import contextlib
import json
import io
from .reciprocal import trial


class Symmetric(unittest.TestCase):
    def test_reciprocal_pairs(self):
        for kind in ('efie','sheet','opaque','material'):
            with self.subTest(kind=kind),contextlib.redirect_stdout(io.StringIO()) as stream:
                trial(kind,True,66,1)
                result = json.loads(stream.getvalue())
                self.assertLess(result['relative_skew'],1.e-12)
                self.assertLess(result['relative_residual'],2.e-10)
