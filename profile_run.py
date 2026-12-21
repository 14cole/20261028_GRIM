import cProfile,pstats,sys
import trial
key=sys.argv[1]
d=trial.Path('work')/key
d.mkdir()
c=cProfile.Profile()
c.runcall(trial.entry,key,'stock',0,d,'time0')
pstats.Stats(c).strip_dirs().sort_stats('tottime').print_stats(32)
pstats.Stats(c).strip_dirs().sort_stats('cumtime').print_stats(42)
