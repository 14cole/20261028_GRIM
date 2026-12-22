"""Create independent versions of the timing and audit drivers with explicit routing."""
from pathlib import Path
import shutil
for a,b in [('adaptive','refined'),('combo','onlycross'),('combined','onlycross'),('fast','stock'),('native','stock')]:
    Path(a).symlink_to(b)
shutil.copyfile('study71/runner.py','q/runner.py')
p=Path('study71/drive.py').read_text().replace("'repair','narrow','guard'","'repair','narrow','guard','refined','adaptive','onlycross','fast','combined','combo','faronly','tuned'")
p=p.replace('    panels.install()', '''    panels.install()
    if root in ('adaptive','combined','fast','combo','tuned'):
        import interval
        interval.install()
    if root in ('combined','tuned','faronly'):
        import tunedfar
        tunedfar.install()''')
Path('q/drive.py').write_text(p)
