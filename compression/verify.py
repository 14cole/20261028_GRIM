"""Offline consistency check. No solver import or modification to saved results."""
import os,csv,tempfile,shutil
from pathlib import Path
from report import table
from compare import assemble,read
from gates import outputs
from details import summary

def verify(root):
    original=Path.cwd()
    with tempfile.TemporaryDirectory() as d:
        try:
            temp=Path(d).resolve()/'data'
            shutil.copytree(root,temp)
            table(temp)
            for name in ('coverage.csv','traces.csv'):
                assert (temp/name).read_bytes()==(root/name).read_bytes()
            tt={r['name']:r for r in csv.DictReader((root/'traces.csv').open())}
            assert len(list(csv.DictReader((root/'coverage.csv').open())))==26
            n=0
            for file in sorted(root.glob('*/details.csv')):
                cohort=file.parent.name
                os.chdir(temp/cohort)
                out=assemble()
                assert (temp/cohort/'comparisons.csv').read_bytes()==(root/cohort/'comparisons.csv').read_bytes()
                expected=list(csv.DictReader(file.open()))
                actual=[summary(z) for z in out]
                assert len(expected)==len(actual)
                for row,projected,record in zip(expected,actual,out):
                    assert row=={k:str(v) for k,v in projected.items()}
                    assert record['requests']==int(tt[record['tag']]['total'])
                    assert record['checked_columns']==722
                    assert int(row['HH_above_target'])+int(row['VV_above_target'])==record['field_miss']
                    n+=1
            os.chdir(temp/'mid')
            dense,ref=read('mid-lu')
            base,_=read('mid-base')
            final,_=read('mid-b28')
            factors=list(csv.DictReader((temp/'factors/factorial.csv').open()))
            assert len(factors)==4
            for test in factors:
                os.chdir(temp/('mid' if test['factor']=='original' else 'factors'))
                m,x=read(test['name'])
                assert m['digest']==test['sha256']==(base if test['allow']=='1' else final)['digest']
                assert m['snapshot']==dense['snapshot']
                g,_=outputs(x,ref)
                assert float(test['hh'])==g['hh'] and float(test['vv'])==g['vv']
                assert int(test['queries'])==int(tt[test['name']]['total'])
            assert n==22
            print(n,'cells,',722*n,'field and stored residual comparisons')
        finally:os.chdir(original)
if __name__=='__main__':
    if not __debug__:raise RuntimeError('Enable assertions.')
    verify(Path(__file__).resolve().parent/'data')
