"""Run the literal archived job and observe whether any Dense repricing starts."""
import json
import re
import runpy
from pathlib import Path
import resource
import sys
import time

here = Path(__file__).resolve().parent
root = Path.cwd()
outdir = root / 'control-results'
outdir.mkdir(exist_ok=True)
name = sys.argv[1]
geometry, frequency, grant = {
    'nested18_13': ('nested_auto.geo', 18, 13),
    'coated120_4': ('coated_auto.geo', 120, 4),
}[name]
sys.path.insert(0, str(root / 'tools' / 'GHOST'))
from ghost_backend.execution import selection, options

reprice_calls = []
def observe_call(arguments, active):
    reprice_calls.append(dict(frequency=arguments['frequencies_ghz'], basis_order=active['basis_order'],
        remaining_budget_gib=options.allocated_memory_budget(), worker_booked=options.has_memory_booking()))
    return real_plan(arguments, active)
real_plan = selection.dense_retry_selection
selection.dense_retry_selection = observe_call

start = time.monotonic()
prefix = outdir / name
sys.argv = [str(here / 'claude_cert.py'), str(root), str(here / geometry),
            str(frequency), str(prefix), '--budget', str(grant)]
runpy.run_path(sys.argv[0], run_name='__main__')
actual = json.loads(prefix.with_suffix('.json').read_text())
stock = json.loads((here / (name + '.json')).read_text())
pattern = r'condition_est_max=([\d.e+-]+) exceeds limit'
def conditions(run):
    return [float(x) for x in re.findall(pattern,run['message'])]
measured = conditions(actual)
control = conditions(stock)
attempts = actual.get('diagnostics', {}).get('adaptive_failures', [])
mapped = sorted({Path(line.split()[-1]).name for line in Path('/proc/self/maps').read_text().splitlines() if '/libghost_' in line and '.so' in line})
checks = dict(
    same_refusal=(actual['outcome'],actual['error']) == ('raised',stock['error']),
    same_quality_estimates=(len(measured)==len(control)>0 and all(abs(a/b-1) <= .01 for a,b in zip(measured,control))),
    all_conditions_over_limit=all(v > 1e6 for v in measured),
    no_reprice_call=not reprice_calls,
    no_reprice_evidence=not any('dense_retry' in step for item in attempts for step in item['steps']),
    no_reprice_progress=not any('Dense retry on mesh' in event[1] for event in actual['progress']),
    no_fields_published=not prefix.with_suffix('.npz').exists(),
    native_loaded=bool(mapped),
)
if name=='coated120_4':
    checks['failed_reference_admission']='No compatible backend fits the 4.00 GiB solve budget' in actual['message']
record = dict(checks=checks,outcome=actual['outcome'],error=actual['error'],message=actual['message'],
    conditions=measured,stock_conditions=control,reprice_calls=reprice_calls, native_mapped=mapped,
    peak_process_rss_gib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024**2,
    wall_seconds=time.monotonic()-start)
(prefix.with_suffix('.check.json')).write_text(json.dumps(record,indent=2)+'\n')
print(json.dumps(record, indent=2))
if not all(checks.values()):
    raise SystemExit(1)
