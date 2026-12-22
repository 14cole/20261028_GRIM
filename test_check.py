"""Supply the output root of a completed small audit. All edits are in memory."""
from pathlib import Path
from unittest.mock import patch
import sys,unittest,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
import check
d=Path(sys.argv.pop(1))/'workers1'/'ramp'

class Offline(unittest.TestCase):
    def test_reference(self):
        self.assertLess(check.check(d,1),1e-10)
    def corrupt(self,tag,change):
        read=Path.read_bytes
        def intercept(p):
            v=read(p)
            if p.name==tag+'.json':
                r=json.loads(v)
                change(r)
                return json.dumps(r).encode()
            return v
        with patch.object(Path,'read_bytes',intercept):
            with self.assertRaises(AssertionError):check.check(d,1)
    def test_missing_column(self):
        self.corrupt('light',lambda r:r['batches'].pop())
    def test_numerical_miss(self):
        self.corrupt('dense',lambda r:r['batches'][0]['audit']['paired'].__setitem__(1,2e-12))
    def test_wrong_workflow(self):
        self.corrupt('light',lambda r:r['parts'][0].update(shared_query_targets=1))
    def test_broken_solution(self):
        self.corrupt('paired',lambda r:r['batches'][1].update(x='0'*64))
    def test_broken_field(self):
        self.corrupt('light',lambda r:r.update(fields='0'*64))
if __name__=='__main__':unittest.main(verbosity=2)
