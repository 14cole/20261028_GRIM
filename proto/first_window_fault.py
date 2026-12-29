"""Reduce the old H mutation test to the first exported impedance before attachment."""
from first_run import *
folder=root/'out/first_mut'
with zipfile.ZipFile(root/'grim.zip') as z:
    for f in z.infolist():
        if f.filename.startswith('GRIM_Backend/'):z.extract(f,folder/'src')
s=(folder/'compare.py').read_text()
marker='        host.attach_to_ghost_button.click()'
assert marker in s
s=s.replace(marker,'        w.hide()\n        return\n'+marker,1)
(folder/'window_only.py').write_text(s)
s=(folder/'mutate.py').read_text().replace("'compare.py'","'window_only.py'").replace('timeout=110','timeout=300').replace("Path('out',key+","Path('out','window-'+key+")
(folder/'unit_window.py').write_text(s)
if not (folder/'out/sample.csv').exists():shutil.copyfile(root/'out/first/out/sample.csv',folder/'out/sample.csv')
sub(folder,['unit_window.py','H'],'window_fault',environment(folder),None)
