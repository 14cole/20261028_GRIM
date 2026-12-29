from t2_run import *
import tempfile,shutil,importlib
# Use a copy with only the signed permeability update broken. Keep canonical
# ibc.compute for provenance and import the edited module under a second name.
with tempfile.TemporaryDirectory(dir='out') as tmp:
    location=Path(tmp)/'mutant'
    location.mkdir()
    (location/'__init__.py').touch()
    for leaf in ('worst_case.py','compute.py'):
        shutil.copyfile(Path(c.__file__).with_name(leaf),location/leaf)
    target=location/'worst_case.py'
    original=target.read_text()
    fault=original.replace('properties[1][rows] * mu','properties[1][rows] * 1.')
    assert original!=fault
    target.write_text(fault)
    sys.path.insert(0,tmp)
    sys.modules['mutant.compute']=c
    mutant=importlib.import_module('mutant.worst_case')
    for j in jobs[:6]:
        box=mutant.SharedBox(j['GHz'],layers(j),cfg(j))
        got=float(mutant.highest(mutant.Scattering(j['GHz'],[0.],'te',box),range(len(j['GHz'])),box.starts)[0].max())
        print(j['name'],got,j['lower'],abs(got-j['lower'])>.1)
