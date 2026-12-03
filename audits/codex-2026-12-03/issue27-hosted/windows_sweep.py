"""Adapt only the POSIX sampling functions and the spawn-safe launcher for the public sweep."""
from pathlib import Path
import sys


def main():
    path=Path(sys.argv.pop(1))
    source=path.read_text()
    start=source.index("def tree():")
    end=source.index("class Sampler(", start)
    tree="""def tree():
    import psutil
    proc=psutil.Process()
    processes=[proc,*proc.children(recursive=True)]
    rss=0
    for p in processes:
        try:
            rss+=p.memory_info().rss
        except (psutil.NoSuchProcess,psutil.AccessDenied):
            pass
    return len(processes),rss


"""
    source=source[:start]+tree+source[end:]
    old="len(os.sched_getaffinity(0))"
    assert source.count(old)==1
    source=source.replace(old,"len(__import__('psutil').Process().cpu_affinity())")
    sys.argv[0]=str(path)
    exec(compile(source,str(path),"exec"),{"__name__":"__main__","__file__":str(path)})


if __name__=="__main__":
    main()
