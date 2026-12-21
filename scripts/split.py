from pathlib import Path
s=Path("src/version.py").read_text()
def edit(a,b):
 global s
 assert s.count(a)==1,a
 s=s.replace(a,b)
edit("calls=[];probes=", "keep=[[],[]]; stats=[];calls=[];probes=")
edit("buffers[channel].append((rhs.copy(),x.copy(),gen()))","""held=(rhs-factor.a.matmul(x)) if not dense else None
            buffers[channel].append((rhs.copy(),x.copy(),gen(),held))""")
edit("for b,y,g in reversed(final):","for b,y,g,h in reversed(final):")
edit("col=int(np.argmax(ph))","""denom=norm*np.max(abs(y),axis=0)+np.max(abs(b),axis=0)
                    each=abs(r)/denom
                    subset=np.asarray(samples[chan])
                    keep[chan].append((each.max(axis=1),np.max(each[subset],axis=0),
                        np.max(abs(h)/denom,axis=0),np.max(abs(r-h)/denom,axis=0),ph,
                        np.max(abs(h),axis=0)/np.max(abs(b),axis=0),
                        np.max(abs(r-h),axis=0)/np.max(abs(b),axis=0)))
                    col=int(np.argmax(ph))""")
edit("target={}", """for idx,L in enumerate(keep):
        if not L:continue
        rows=np.max([q[0] for q in L],axis=0)
        ys=[np.concatenate([q[k] for q in L]) for k in range(1,7)]
        picked,solve,op,total,sh,ap=ys
        over=np.where(rows>1e-12)[0]
        z=samples[idx]
        st=dict(channel=idx,samples=len(z),badrows=over.tolist(),rows_top=[[int(k),float(rows[k])]for k in np.argsort(-rows)[:6]],miss_angles=np.where(total>1e-12)[0].tolist(),peak_angle=int(total.argmax()),exact_sample=float(picked.max()),solve=float(solve.max()),op=float(op.max()),ph=float(total.max()),solve_rhs=float(sh.max()),op_rhs=float(ap.max()),eq=max(q[4]for q in checks if q[0]==idx))
        if len(over):
            t=maps[idx]
            st['hit']={}
            for multiple in (1,2,4):
                count=min(multiple*len(z),len(rows))
                hits=0
                for drawno in range(1,2049):
                    chosen=hm._validation_rows(t.tree,count,np.random.default_rng(drawno))
                    hits+=int(np.any(rows[t.order[chosen]]>1e-12))
                st['hit'][count]=hits
        stats.append(st)
    target={}""")
edit("out=dict(target=target","out=dict(stats=stats,target=target")
edit("start=time.perf_counter()","""if tag.startswith("tight"): hm.fit_tolerance=lambda oracle:1e-13
    if tag.startswith("corr"):
        from contrast import refinement
        refinement('A')
    start=time.perf_counter()""")
edit('peak=resource.getrusage','peakrss=resource.getrusage')
edit('rss=peak,sha','rss=peakrss,sha')
Path("src/diag.py").write_text(s)
