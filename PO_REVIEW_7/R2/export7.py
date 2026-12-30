"""Export the combined trial as a reviewable patch. Does not apply it."""
import difflib
import inspect
from replay import HERE,origin
from nearby7 import trial
from GRIM_Backend.po.calculation import joints

if __name__=='__main__':
    origin()
    saved={}
    with trial('raw',saved):
        assert len(saved)==4
    before=inspect.getsource(joints)
    after=before.replace('class Joints:',saved.pop('helper')+'\n\nclass Joints:')
    for method,code in saved.items():
        original=inspect.getsource(getattr(joints.Joints,method))
        assert after.count(original)==1
        after=after.replace(original,code)
    compile(after,'trial_joints.py','exec')
    path='GRIM_Backend/po/calculation/joints.py'
    diff=difflib.unified_diff(before.splitlines(True),after.splitlines(True),
                              fromfile='a/'+path,tofile='b/'+path,n=2)
    text=''.join('\n' if line==' \n' else line for line in diff)
    (HERE/'joint_trial.patch').write_text(text,encoding='utf-8')
