from fuzz import *
if __name__=='__main__':
    with open('invariants.csv','w',newline='') as out:
        w=csv.writer(out)
        w.writerow(['seed','variant','fields','max_complex_m','max_abs_dB'])
        for seed in range(0,72,3):
            a=trial(seed,detail=True)
            for opt in ['move','turn','trim']:
                b=trial(seed,opt,True)
                ref=a[::2,1:,:1] if opt=='trim' else a
                w.writerow([seed,opt,b.size,abs(b-ref).max(),abs(20*np.log10(abs(b/ref))).max()])
            out.flush()
