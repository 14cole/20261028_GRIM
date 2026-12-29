from compare import *
from tempfile import TemporaryDirectory
base=Path('../maxwell')
files=[base/('po_'+k+'_5_1_'+m+'.grim') for m in ('all','hyb') for k in ('four','cup')]
meshes=[base/(k+'1.stl') for k in ('four','cup')]
def expect_fail(action):
 try:action()
 except (ValueError,FileExistsError) as e:print(type(e).__name__,str(e).split(':')[0]);return
 raise AssertionError('unexpected success')
with TemporaryDirectory() as tmp:
 p=Path(tmp)
 rows,info=compare(files,meshes)
 assert len(rows)==216 and info['two_pairs']==216
 publish(rows,info,p/'test')
 expect_fail(lambda:publish(rows,info,p/'test'))
 expect_fail(lambda:compare(files,meshes[::-1]))
 expect_fail(lambda:compare([files[0],files[3]]))
 expect_fail(lambda:compare([files[0],files[1],files[3],files[2]]))
 with np.load(files[1]) as g:parts=dict(g)
 parts['azimuths']=parts['azimuths'][::-1];parts['rcs_complex']=parts['rcs_complex'][::-1]
 def fixture():
  with (p/'probe.grim').open('wb') as g:np.savez(g,**parts)
  return compare([files[0],p/'probe.grim'])
 ordered,summary=fixture()
 assert [r[:10] for r in ordered]==[r[:10] for r in rows]
 parts['azimuths']=parts['azimuths'][:-1];parts['rcs_complex']=parts['rcs_complex'][:-1]
 missing,summary=fixture()
 assert summary['paired_rows']==204 and sum(r[6] is None for r in missing)==12
 parts['azimuths'][0]=parts['azimuths'][1]
 expect_fail(fixture)
 print('Grid, reorder, missing-sample, mesh, mode and no-overwrite checks passed')
