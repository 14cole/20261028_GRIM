"""Paired-output publication, forced process stops and deterministic scheduling."""
from common import *

def main():
    with open('builds.csv','w',newline='') as f:
        w=csv.writer(f)
        w.writerow(['case','boundary','status','recipe_body','total_m2','parts_m2','current','source_warnings','backups','replay_m2'])
        trials=[('normal','none'),('interleaved_save','before_plan'),('input_replaced','after_run'),('input_replaced','after_save')]
        steps=['recipe_1','old_parts_moved','new_parts','old_total_moved','new_total','recipe_2']
        for case in ['enospc_once','enospc_repeated','exit_after']:
            if case=='exit_after' and not hasattr(os,'fork'):
                continue
            trials.extend((case,s) for s in steps)
        trials.append(('no_hardlinks','new_parts'))
        for case,step in trials:
            with tempfile.TemporaryDirectory() as t:
                a,b,out,parts,recipe=setup(t)
                a.build(out)
                assert (power(out),power(parts))==(4.,1.)
                orig_run=h.run_recipe
                orig_rep,orig_link=os.replace,os.link
                num=hits=0
                def schedule(path,**kwargs):
                    if case=='interleaved_save':
                        a.save(path)
                    res=orig_run(path,**kwargs)
                    if case=='input_replaced' and step=='after_run':
                        # Atomic source refresh after publication and before the final recipe save.
                        data(Path(t)/'bb.grim',1,True)
                    return res
                def hook(action,source,dest,*args,**kwargs):
                    nonlocal num,hits
                    source,dest=Path(source),Path(dest)
                    tag=None
                    if dest==recipe:
                        num+=1
                        tag='recipe_'+str(num)
                    elif dest==out: tag='new_total'
                    elif dest==parts: tag='new_parts'
                    elif source==out: tag='old_total_moved'
                    elif source==parts: tag='old_parts_moved'
                    if tag==step and case.startswith('enospc') and (not hits or case=='enospc_repeated'):
                        hits+=1
                        raise OSError(errno.ENOSPC,'simulated no space')
                    if case=='no_hardlinks' and action is orig_link:
                        raise OSError(errno.EPERM,'simulated link refusal')
                    result=action(source,dest,*args,**kwargs)
                    if tag==step and case=='exit_after':
                        os._exit(81)
                    return result
                def build():
                    with patch.object(h,'run_recipe',schedule),patch.object(os,'replace',lambda *a,**kw:hook(orig_rep,*a,**kw)),patch.object(os,'link',lambda *a,**kw:hook(orig_link,*a,**kw)):
                        b.build(out)
                status='ok'
                if case=='exit_after':
                    pid=os.fork()
                    if pid==0:
                        try: build()
                        except BaseException: os._exit(82)
                        os._exit(0)
                    code=os.waitstatus_to_exitcode(os.waitpid(pid,0)[1])
                    assert code==81, (case,step,code)
                    status='exited'
                else:
                    try: build()
                    except Exception as e: status=type(e).__name__
                if case=='input_replaced' and step=='after_save':
                    data(Path(t)/'bb.grim',1,True)
                loaded=load(recipe)
                row=[case,step,status,Path(loaded.values.base_grim).stem,power(out),power(parts),loaded.result_is_current,
                     len(loaded.source_warnings),len(list(Path(t).glob('*.backup')))]
                replay=''
                if case in ['normal','interleaved_save','input_replaced']:
                    h.run_recipe(recipe)
                    replay=power(out)
                print(*row,replay,flush=True)
                w.writerow([*row,replay])
                f.flush()

if __name__=='__main__':
    main()
