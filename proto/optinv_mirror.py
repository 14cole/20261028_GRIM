"""Second family, a smaller thickness tolerance."""
from optinv_cap import *
jobs[-1]=json.load(open('cases/optinv_mirror.json'))
report=evaluate(ds,1,'mirror')
assert report['warning'] and report['best_regret']>10
