"""Run individual solves with the archived cone grids and probes."""
from cone import HERE,Path,geometry,probes,sys
from bench import bench
if __name__=='__main__':
    out,name,mode=sys.argv[1:]
    bench(Path(out),mode,geometry(),probes(),name,HERE)
