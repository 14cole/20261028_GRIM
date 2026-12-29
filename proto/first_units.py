"""The old inch mutation omitted the newer absolute-units regression test."""
from first_run import *
folder=root/'out/first_mut'
s=(folder/'suite_mutations.py').read_text()
old="['test_inverse_design','test_studies','test_handoff']"
assert s.count(old)==1
s=s.replace(old,"['test_stack_solver.AbsoluteUnits']").replace("'inch':","'inch-new':")
(folder/'unit_check.py').write_text(s)
sub(folder,['unit_check.py','inch-new'],'suite_extra',environment(folder))
