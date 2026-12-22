from pathlib import Path
p=Path('lab/run.py')
s=p.read_text()
s=s.replace("                with (where/f'{tag}-x", """                if (where/'split').exists():
                    rr=rhs-factor.a.matmul(x)
                    with (where/f'{tag}-r{i}.npy').open('xb') as fp:np.save(fp,rr,allow_pickle=False)
                with (where/f'{tag}-x""")
s=s.replace('                    p0,q=factor.backward_errors_by_column(y,rhs,rhs-factor.a@y)',"""                    residual=rhs-factor.a@y
                    p0,q=factor.backward_errors_by_column(y,rhs,residual)
                    if (where/'split').exists():
                        retained=np.load(where/f'{name}-r{i}.npy')
                        terms=[retained,residual-retained]
                        r.setdefault('decompose',{})[name]=[float(factor.backward_errors_by_column(y,rhs,z)[1].max()) for z in terms]""")
p.write_text(s)
