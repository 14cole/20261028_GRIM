"""Counterexamples for the record checks. No backend imports or solver execution."""
import unittest
from summarize import json,Path,screen,case_rows,totals,paths

class Archive(unittest.TestCase):
    def setUp(self):
        self.d=json.loads(Path("large/prism.json").read_text())
    def check(self):
        return screen(self.d,"prism",3.7,"large")
    def test_drift(self):
        self.d['arms']['maps']['components'][1]='drift'
        with self.assertRaises(AssertionError):self.check()
    def test_repeat_changed(self):
        self.d['paired'][1][2]['hashes'][0]='drift'
        with self.assertRaises(AssertionError):self.check()
    def test_repeat_missing(self):
        self.d['paired'][0].pop()
        with self.assertRaises(AssertionError):self.check()
    def test_nan(self):
        self.d['batches'][0]['maps']['scaled']=float("nan")
        with self.assertRaises(AssertionError):self.check()
    def test_gate_misses_visible(self):
        self.d['batches'][0]['maps'].update(over=4,scaled=3e-12)
        self.d['versus_dense'].update(misses=2,field=[4e-10,2e-10])
        data=[x for x in case_rows(self.d,'large',self.check()) if x['mode']=='maps']
        item=totals(data)
        self.assertEqual([item['misses'],item['over'],item['field']],[2,4,4e-10])
    def test_records(self):
        self.assertEqual(len(list(paths())),19)
        for p,k,s,g in paths():
            d=json.loads(p.read_text())
            screen(d,k,s,g)
if __name__=='__main__':unittest.main()
