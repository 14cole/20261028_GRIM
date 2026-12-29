"""No actual disk filling. All destructive I/O targets a new temporary folder."""
from common import *
from GRIM_Backend.assembly.recipe import saved_files

def csv_sources(parent,vehicle,i):
    point=parent/f'p{i}.csv'
    line=parent/f'l{i}.csv'
    point.write_text(f'placement_id,dataset_id,x,y,z,nx,ny,nz,roll_x,roll_y,roll_z\np,item,{i},0,0,0,0,1,1,0,0\n')
    line.write_text(f'line_id,dataset_id,segment_index,x1,y1,z1,x2,y2,z2,n1x,n1y,n1z,n2x,n2y,n2z\nl,gap,1,1,1,0,2,{i},0,0,0,1,0,0,1\n')
    vehicle.values.point_locations_csv=str(point)
    vehicle.values.line_locations_csv=str(line)
    return point.read_bytes(),line.read_bytes()

def main():
    with open('saves.csv','w',newline='') as f:
        w=csv.writer(f)
        w.writerow(['case','boundary','status','recipe_body','points','lines','source_warnings','path_length'])
        cases=[('ok','complete'),('permission','directory'),('long_tree','complete'),('long_name','complete')]
        for where in ['points','lines','json_fsync','json_replace']:
            cases.append(('enospc_once',where))
            if hasattr(os,'fork'):
                cases.append(('exit_after',where))
        cases.extend([('enospc_persistent','points'),('enospc_once','partial_point'),('interleave_failure','json_replace')])
        for case,step in cases:
            with tempfile.TemporaryDirectory() as t:
                folder=Path(t)/'test'
                if case=='long_tree':
                    folder=folder/('x'*150)/('y'*150)
                folder.mkdir(parents=True)
                a,b,*_=setup(t)
                old=csv_sources(Path(t),a,1)
                new=csv_sources(Path(t),b,2)
                r=folder/('v.assembly.json' if case!='long_name' else 'v'*233+'.assembly.json')
                p,l=[saved_files(r)[k] for k in ['point','line']]
                if case!='long_name':a.save(r)
                if case=='permission':folder.chmod(0o555)
                copy,rep,sync,write_bytes=shutil.copyfile,os.replace,os.fsync,Path.write_bytes
                def at(label,action,*args,**kwargs):
                    if label==step and case=='interleave_failure':
                        # A different writer successfully saves before this writer sees failure.
                        c=Vehicle(Path(t)/'aa.grim')
                        with patch.object(os,'replace',rep):
                            c.save(r)
                        assert Path(load(r).values.base_grim).stem=='aa'
                    if label=='points' and (step=='partial_point' or case=='enospc_persistent'):
                        with p.open('wb') as stream:
                            stream.write(new[0][:9])
                        raise OSError(errno.ENOSPC,'simulated partial copy')
                    if label==step and case in ('enospc_once','interleave_failure'):
                        raise OSError(errno.ENOSPC,'simulated no space')
                    val=action(*args,**kwargs)
                    if label==step and case=='exit_after':
                        os._exit(81)
                    return val
                def restore(file,content):
                    if case=='enospc_persistent' and file==p:
                        with p.open('wb'):
                            raise OSError(errno.ENOSPC,'simulated restore failure')
                    return write_bytes(file,content)
                def attempt():
                    with patch.object(shutil,'copyfile',lambda s,d:at('points' if d==p else 'lines',copy,s,d)),patch.object(os,'replace',lambda *args:at('json_replace',rep,*args)),patch.object(os,'fsync',lambda fd:at('json_fsync',sync,fd)),patch.object(Path,'write_bytes',restore):
                        b.save(r)
                status='ok'
                try:
                    if case=='exit_after':
                        pid=os.fork()
                        if pid==0:
                            try: attempt()
                            except BaseException: os._exit(82)
                            os._exit(0)
                        assert os.waitstatus_to_exitcode(os.waitpid(pid,0)[1])==81
                        status='exited'
                    else:
                        attempt()
                except Exception as e:
                    status=type(e).__name__+'_'+str(getattr(e,'errno','na'))
                finally:
                    if case=='permission':folder.chmod(0o755)
                def state(path,i):
                    if not path.exists():return 'missing'
                    content=path.read_bytes()
                    return 'A' if content==old[i] else 'B' if content==new[i] else str(len(content))+' bytes'
                loaded=load(r) if r.exists() else None
                row=[case,step,status,Path(loaded.values.base_grim).stem if loaded else 'missing',
                     state(p,0),state(l,1),len(loaded.source_warnings) if loaded else '',len(str(r))]
                print(*row,flush=True)
                w.writerow(row)
if __name__=='__main__':
    main()
