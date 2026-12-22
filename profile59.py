from pathlib import Path
import sys,cProfile,pstats
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent/'pilot'))
import trial
key=sys.argv[1]
d=root/'work'/key
d.mkdir(exist_ok=True)
c=cProfile.Profile()
c.runcall(trial.entry,key,'stock',0,d,'timeprof')
pstats.Stats(c).strip_dirs().sort_stats('tottime').print_stats(27)
pstats.Stats(c).strip_dirs().sort_stats('cumtime').print_stats(68)
