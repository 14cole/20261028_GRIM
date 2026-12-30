from study import *
import tempfile,time,csv
from GRIM_Backend.po.workspace import MeshSurvey
def run():
    with tempfile.TemporaryDirectory() as d, (HERE/'survey.csv').open('w') as out:
        cases=list(fixtures(Path(d)))[::2]
        w=csv.writer(out,lineterminator='\n')
        w.writerow(['run','shape','full_wall_s','full_cpu_s','read_wall_s','read_cpu_s'])
        for i in range(3):
            for mesh,_ in cases:
                row=[i,mesh.stem]
                for held in [False,True]:
                    start,cpu=time.perf_counter(),time.process_time()
                    s=MeshSurvey(str(mesh),held=held)
                    s._thread.join()
                    assert not s.problem and len(s.speeds)==(0 if held else 4),s.problem
                    row.extend([time.perf_counter()-start,time.process_time()-cpu])
                w.writerow(row)
if __name__=='__main__':run()
