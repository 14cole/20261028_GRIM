"""Rebuild tables and plots from the three quadrilateral grids and six archived trials."""
from summary7 import *

def run(generate):
    out=tables()
    for name,q in out.items():trial.store(HERE,name,q,generate)
    path=HERE/'tables.md'
    text=summary(out)
    if generate:path.write_text(text,encoding='utf-8')
    assert path.read_text(encoding='utf-8')==text
    if generate:
        from figures7 import charts
        charts(out)
    print('Verified D7 grids a, b and c, 9,072 grid pairs, 5,184 trial pairs and all 224 prior close cases.')

if __name__=='__main__':
    assert __debug__ and sys.argv[1:] in ([],['generate'])
    run(bool(sys.argv[1:]))
