"""Replay the earlier solver on exactly the assembled B/F871 matrix blocks."""
from half import half_slope,model,mesh,patch,Path,np,HERE,sys

def benchmark(work):
    grid='swept'
    build=np.load(work/'built.npz')
    assert build['name']==grid
    stream=model.stream
    case,MHz,rule,span=model.sets[grid]
    assert case=='B' and span==16
    files=iter([work/'wall',work/'cross'])
    with half_slope(),patch.object(mesh,'make',model.drawing.swept), \
         patch.object(stream.tempfile,'TemporaryFile',lambda:next(files).open('rb')), \
         patch.object(stream,'build_wall',lambda *args:None), \
         patch.object(stream,'build_cross',lambda *args:None):
        prior=stream.run(work/'enhanced',32,span,56,rule=rule,f=MHz/1000)
    assert prior['disk_bytes']==build['disk']
    np.savez_compressed(HERE/'B_plain.npz',**prior)
if __name__=='__main__':benchmark(Path(sys.argv[1]))
