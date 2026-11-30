"""Rebuild the reported reference scores, integrity checks and narrative."""
from pathlib import Path
import json
import subprocess
import sys
from score import fields,error
from verify import validate

R=Path(__file__).resolve().parent
jobs=Path(sys.argv[1]).resolve()
keys={'notch':'notch-p3-h37-d20-r0.56-g1-floor8e-09','twin':'twin-p3-h32-d17-r0.54-g2-floor1e-08'}
subprocess.run([sys.executable,str(R/'score.py'),str(jobs),'--notch',keys['notch'],'--twin',keys['twin']],check=True)
r=json.loads((R/'rescore.json').read_text())
n=r['notch']; t=r['twin']
def v(row): return row['TE']
def fmt(row): return f"{row['TE']:.2g} TE and {row['TM']:.2g} TM"
def fields_delta(c,key1,key2):
    return error(fields(R/'results'/key1/'fields.npz'),fields(R/'results'/key2/'fields.npz'))
early=fields_delta('notch','notch-p3-h27-d16-r0.5-g1','notch-p3-h33-d18-r0.56-g1')
shift=fields_delta('notch','notch-p3-h33-d18-r0.56-g1','notch-p3-h33-d20-r0.5-g1-floor1e-08')
last_n=n['refinements']['notch-p3-h33-d20-r0.5-g1-floor1e-08']
last_t=t['refinements']['twin-p3-h30-d15-r0.57-g2']
c6=n['claude']['nystrom_notch_15_8_12']['error']
t12=t['claude']['nystrom_twin_15_12_16']['error']
t16=t['claude']['nystrom_twin_15_16_20']['error']
text=f"""The notch (8,12) result survives independent scoring at {fmt(c6)}. The two finest cubic references use 10 and 8 nm endpoint limits and differ by {fmt(last_n)}. Comparing two coarser references with the same 60 nm cutoff gave {fmt(early)}, but changing that cutoff and the grading ratio at 33 panels per wavelength moved the field by {fmt(shift)}. A refinement sequence can hide a shared reference-mesh limitation. The separate finest quadratic check differs from the final cubic result by {fmt(n['refinements']['notch-p2-h45-d16-r0.5-g1'])}. A further attempt at 3 nm refused inside polynomial near quadrature. The geometry, process record and exception are saved. The few-parts-per-billion notch rankings are sensitive to these choices.

The 15 GHz twin (12,16) gives {fmt(t12)} against cubic Galerkin, compared with 2.29e-6 TE against its own (16,20). The (16,20) field still has {fmt(t16)} disagreement. The last two cubic references move by {fmt(last_t)}. The independent quadratic check differs by {fmt(t['refinements']['twin-p2-h40-d13-r0.5-g2'])}. The TE discrepancy is resolved even against the larger quadratic-cubic spread; sub-part-per-billion TM differences are more reference-sensitive.

Extending the simultaneous Nyström order-and-depth change from (12,16) to (16,20) on the twin gives a TE error/change ratio of {t['nystrom_refinement_pairs']['12_16->16_20']['fine_error_over_change']['TE']:.3f}. Claude's earlier 0.44 maximum holds for the original 16 comparisons. An empirical maximum from those levels cannot serve as a safety factor on unseen levels. For twin TE, refining depth alone from (8,8) to (8,12) changes the field by {t['nystrom_refinement_pairs']['8_8->8_12']['change']['TE']:.3g}, while the finer field is {t['nystrom_refinement_pairs']['8_8->8_12']['fine_error']['TE']:.3g} away from the independent reference.

The fixed-setting Nyström measurements support continued research on conductors. They do not establish an automatic choice of order, a reliable field-accuracy certificate or a general speed advantage. Production code was unchanged. Windows and a physical 32 GB desktop were not tested. The later fresh-process records confirm both libghost_far.so and libghost_table.so mapped into GHOST on Linux.
"""
(R/'interpretation.txt').write_text(text)
(R/'geometry-check.json').write_text(json.dumps(validate(R/'results'),indent=2)+'\n')
subprocess.run([sys.executable,str(R/'make_report.py')],check=True)
